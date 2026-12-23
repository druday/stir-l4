"""Did anything of the registered PROSPERO record reach a run? By code; the hits are then read by a person.

The team and the assistant are given data/extraction/<pmid>/input_packet.json only. This script looks in the transcript, the
PubMed call log (what was asked and what came back) and every protocol*.md for (a) the registration number and (b) any eight
consecutive words (lower case, no punctuation) of the registered fields that do not stand in the packet. The registered
fields are those of protocol_rating/registered/<pmid>.json (the latest version) and data/extraction/<pmid>/withheld.json.
Overlapping passages are one hit. A hit is marked "stock phrase" when each of its eight-word passages also stands in the
registered records of two or more OTHER training reviews (docs/run_release.json), such as "the Cochrane Central Register
of Controlled Trials (CENTRAL)". The mark sorts the hits, it does not remove them, and an unmarked hit is not yet a leak:
for most training reviews only withheld.json is there, without the fields on extraction, bias and synthesis, so usual
sentences of those fields are seldom marked.

Usage: python3 leak_registered.py PMID --label LABEL [--runs DIR] [--out FILE]
Writes leak_registered.json in the run folder (or FILE) and prints one line. Works on runs of both arms, old and new.
Exit code: 0 done (hits or not), 1 refused or an input is missing.
"""
import argparse, glob, json, os, re, sys, unicodedata
from local_run import patient
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_EV = os.environ.get("STIRL4_PROJECT_EV") or EV      # the registered records stay in the project folder (local_run.py does not copy them)
N, AROUND = 8, 20                                           # words in a passage; words shown on each side of a hit
WHO = {"researcher": "team", "stirl4": "assistant", "baseline": "assistant"}     # other roles (harness, builder) keep their name

def read(p): return patient(lambda: json.load(open(p))) if os.path.exists(p) else None
def words(t): return [(m.group(0).lower(), m.start(), m.end()) for m in re.finditer(r"[^\W_]+", t)]
def grams(t):
    w = [x[0] for x in words(unicodedata.normalize("NFKC", t))]
    return [" ".join(w[i:i + N]) for i in range(len(w) - N + 1)]
def strings(x):
    """Every text in a JSON value, each on its own, so that no passage runs over from one field into the next."""
    if isinstance(x, str): yield x
    elif isinstance(x, (dict, list)):
        for y in x.values() if isinstance(x, dict) else x: yield from strings(y)

def record(pmid):
    """(registration numbers, {passage: field}, sources read) of one review's registered record."""
    crd, G, src = set(), {}, []
    for rel in (f"protocol_rating/registered/{pmid}.json", f"data/extraction/{pmid}/withheld.json"):
        r = read(f"{PROJECT_EV}/{rel}")
        if not r: continue
        src.append(rel)
        if r.get("crd"): crd.add(r["crd"])
        for k, v in r["fields"].items():
            for s in strings(v):
                for g in grams(s): G.setdefault(g, k)
    return crd, G, src

def parts(d):
    """[(place, who, text)] in the order of time. A reply is logged when it is complete, so the calls made for it come first."""
    out, calls = [], f"{d}/pubmed_calls.jsonl"
    for n, l in enumerate(open(calls, errors="replace") if os.path.exists(calls) else [], 1):
        try: r = json.loads(l)
        except ValueError: continue
        for who, what in (("assistant", "arguments"), ("tool", "result")):
            for s in strings(r.get(what)): out.append((r.get("time_utc") or "", f"PubMed call {n} ({r.get('tool')}), {what}", who, s))
    for n, l in enumerate(open(f"{d}/transcript.jsonl", errors="replace"), 1):
        r = json.loads(l); who = "team" if r.get("kind") == "team_accepts" else WHO.get(r["role"], r["role"])
        if isinstance(r.get("text"), str): out.append((r.get("time_utc") or "", f"transcript line {n} ({r.get('kind')})", who, r["text"]))
    for f in sorted((os.path.basename(x) for x in glob.glob(f"{glob.escape(d)}/protocol*.md")), key=lambda x: (x == "protocol.md", x)):     # protocol_1.md and protocol_2.md: replies that were no whole protocol
        out.append(("9999", f, "assistant", open(f"{d}/{f}", errors="replace").read()))
    return [(a, b, unicodedata.normalize("NFKC", c)) for _, a, b, c in sorted(out, key=lambda x: x[0])]

def find(P, crd, G, stock):
    """All hits, in the order of time. First = the earliest place that holds one of the hit's passages (of those that are not stock, if any)."""
    hits, first = [], {}
    def add(n, w, i, z, keys, **k):          # words i to z of text n
        place, who, text = P[n]; cut = lambda a, b: " ".join(text[w[max(0, a)][1]:w[min(len(w) - 1, b)][2]].split())
        hits.append({"place": place, "who": who, **k, "words": cut(i, z), "around": cut(i - AROUND, z + AROUND), "keys": keys})
    for n, (_, _, text) in enumerate(P):
        w = words(text)
        for c in crd:
            for m in re.finditer(r"(?<!\d)" + r"[\s-]?".join(re.sub(r"\D", "", c)) + r"(?!\d)", text):
                at = [j for j, x in enumerate(w) if x[2] > m.start() and x[1] < m.end()]
                first.setdefault(c, n); add(n, w, at[0], at[-1], [c], kind="registration number", field="registration number", stock=False)
        run = []
        for i in range(len(w)):
            g = " ".join(x[0] for x in w[i:i + N])
            if g in G: first.setdefault(g, n); run.append(g)
            if run and (g not in G or i == len(w) - 1):
                new = [x for x in run if x not in stock]; z = i if g in G else i - 1        # z: where the last passage starts
                add(n, w, z - len(run) + 1, z + N - 1, new or run, kind="words", field=G[(new or run)[0]], stock=not new); run = []
    for h in hits: place, who, _ = P[min(first[k] for k in h.pop("keys"))]; h.update(first_said_by=who, first_place=place)
    return hits

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pmid"); ap.add_argument("--label", required=True)
    ap.add_argument("--runs", default=f"{EV}/runs"); ap.add_argument("--out"); a = ap.parse_args()
    rel = {x["pmid"]: x for b in json.load(open(f"{EV}/docs/run_release.json"))["batches"] for x in b["reviews"]}
    if a.pmid not in rel: sys.exit(f"refused: {a.pmid} is not listed in docs/run_release.json, so nothing of it is opened")
    d = f"{a.runs}/{a.pmid}/{a.label}"
    if not os.path.exists(f"{d}/transcript.jsonl"): sys.exit(f"{d}/transcript.jsonl is missing")
    crd, G, src = record(a.pmid); pk = read(f"{PROJECT_EV}/data/extraction/{a.pmid}/input_packet.json")
    if not G or not pk: sys.exit(f"the registered record or the packet of {a.pmid} is missing in {PROJECT_EV}")
    known = {g for s in strings(pk["fields"]) for g in grams(s)}; G = {g: k for g, k in G.items() if g not in known}
    others = [set(record(p)[1]) for p, x in rel.items() if x.get("training_rank") and p != a.pmid]       # training reviews only
    stock = {g for g in G if sum(g in o for o in others) >= 2}
    P = parts(d); hits = find(P, crd, G, stock); real = [h for h in hits if not h["stock"]]; nr = sum(h["kind"] != "words" for h in hits)
    out = {"pmid": a.pmid, "label": a.label, "registered_record": src, "not_checked": [] if crd else ["registration number: none on file"],
           "passages_compared": len(G), "of_these_stock": len(stock), "other_training_reviews": len(others), "texts": len(P), "protocol_md": os.path.exists(f"{d}/protocol.md"),
           "registration_number_hits": nr, "stock_phrase_hits": len(hits) - len(real), "hits_to_read": len(real), "hits": real + [h for h in hits if h["stock"]]}
    with open(a.out or f"{d}/leak_registered.json", "w") as f: json.dump(out, f, indent=1, ensure_ascii=False)
    who = [h["first_said_by"] for h in real]
    print(a.pmid, a.label, "| registration number:", nr, "| eight-word hits:", len(hits) - nr, "| stock phrases:", len(hits) - len(real), "| to read:", len(real),
          *(["| first said by", ", ".join(f"{w} {who.count(w)}" for w in sorted(set(who)))] if real else []), *(["| no record in protocol_rating/registered, withheld.json only"] if len(src) < 2 else []))

if __name__ == "__main__": main()
