"""What the cleaning of rate_protocols.py takes out of a protocol, and which words are left that may tell a reader the arm. Code only, no model.

  python3 -B clean_report.py --scripts DIR --out FILE.json NAME=protocol.md [NAME=protocol.md ...]
  python3 -B clean_report.py --scripts DIR --out FILE.json --sorted NAME=sorted.json [...]     after a rating: what the readers were shown of a protocol, and what not
  python3 -B clean_report.py --scripts DIR --out FILE.json --set DIR                            the same for a set rated by score_set.py, by arm; only when all ratings are done

DIR holds rate_protocols.py. For each protocol: what clean() removed, by kind, with its words; the words that TRACE and HINT find in
the cleaned text; the headings that are left; counts of phrases that may be typical of one arm (LOOK_FOR); words before and after.
Nothing is judged here. A person reads the lists.
"""
import argparse, collections, json, os, re, sys

LOOK_FOR = [("simulated team member", r"\b(?:Sam Lee|Jo Park|Chris Diaz)\b"), ("Open: line", r"(?mi)^[ \t>*-]*\**open\**:"), ("(not decided)", r"(?i)\(not decided\)"), ("open point", r"(?i)\bopen points?\b"),
            ("to be confirmed", r"(?i)\bto be (?:confirmed|decided|completed|added|determined|assigned)\b|\bTBC\b|\bTBD\b"), ("square bracket to fill in", r"\[[^\[\]\n]{2,80}\](?!\()"), ("placeholder in brackets", r"(?i)\[(?:[^\[\]\n]*\b(?:name|insert|add|date|number|to be|tbc|institution|e-?mail)\b[^\[\]\n]*)\]"),
            ("recommended", r"(?i)\brecommend\w*"), ("agreed", r"(?i)\bagreed\b"), ("accepted", r"(?i)\baccepted\b"), ("certified", r"(?i)\bcertif\w*"), ("AI or model named", r"(?i)\bAI\b|\bartificial intelligence\b|\blanguage model\b|\bLLM\b|\bClaude\b|\bChatGPT\b|\bassistant\b"),
            ("builder", r"(?i)\bbuilder\b"), ("test records", r"(?i)\btest (?:records?|set)\b"), ("PRISMA-P", r"PRISMA-P"), ("PROSPERO", r"PROSPERO"), ("template words", r"(?i)\btemplate\b"), ("number of records found", r"(?i)\b\d[\d,]* (?:records|hits|results)\b"),
            ("PMID", r"\bPMID\b"), ("reference mark [n]", r"\[\d{1,3}(?:[,\u2013-] ?\d{1,3})*\]"), ("table row", r"(?m)^[ \t]*\|"), ("horizontal line", r"(?m)^[ \t]*(?:-{3,}|\*{3,})[ \t]*$"), ("bullet", r"(?m)^[ \t]*[-*+][ \t]+"), ("numbered line", r"(?m)^[ \t]*\d{1,2}[.)][ \t]+"),
            ("code block", r"(?m)^[ \t]*```"), ("we", r"(?i)\bwe\b"), ("the team", r"(?i)\bthe (?:review )?team\b"), ("will", r"\bwill\b"), ("pilot", r"(?i)\bpilot\w*"), ("emoji or symbol", r"[\u2600-\u27bf\U0001f300-\U0001faff]")]

def words(t): return len(t.split())

def report(P, text):
    cleaned, gone = P.clean(text); kinds = collections.OrderedDict()
    for g in gone: kinds.setdefault(g["what"], []).append(g["text"])
    around = lambda m: cleaned[max(0, m.start() - 70):m.end() + 70].replace("\n", " / ")
    hidden, blocks = P.hide_blocks(cleaned)
    return {"words_before": words(text), "words_after": words(cleaned), "removed_words": sum(words(g["text"]) for g in gone), "removed": {k: v for k, v in kinds.items()},
            "left_TRACE": [around(m) for m in P.TRACE.finditer(cleaned)], "left_HINT": [around(m) for m in P.HINT.finditer(cleaned)],
            "headings": [l.strip() for l in cleaned.split("\n") if P.HEAD.match(l)], "search_strings_hidden_from_the_sorter": [len(b) for b in blocks],
            "counts_before": {k: len(re.findall(p, text)) for k, p in LOOK_FOR}, "counts_after": {k: len(re.findall(p, cleaned)) for k, p in LOOK_FOR}, "cleaned": cleaned}

OPEN = re.compile(r"(?i)\bopen:|not (?:yet )?(?:been )?(?:confirmed|decided|tested|agreed|settled)|to be (?:confirmed|decided|agreed|completed|added|determined)|should confirm|needs? to (?:confirm|decide)|please (?:confirm|check|decide)|my (?:proposal|suggestion)|\bTB[CD]\b")
def shown(P, rec):
    """What sorted.json of a rating gave to the readers under the 12 scored fields, and the lines that stand in no field."""
    text = "\n".join(rec["fields"][i] for i in P.SCORED if rec["fields"][i].strip()); rest = [l.strip() for x in rec.get("other", []) for l in x.split("\n") if P.bare(l)[0] and not P.HEAD.match(l)]
    per = lambda p: len(re.findall(p, text))
    return {"words_shown": words(text), "words_in_no_field": sum(map(words, rest)), "empty_fields": rec.get("empty"), "counts_shown": {k: per(p) for k, p in LOOK_FOR}, "TRACE_shown": [m[0] for m in P.TRACE.finditer(text)],
            "labels_in_no_field": [l for l in rest if words(l) <= 10 and (l.endswith(":") or re.fullmatch(r"\*[^*]+\*", l))], "open_points_shown": [l.strip()[:300] for l in text.split("\n") if OPEN.search(l)], "open_points_in_no_field": [l[:300] for l in rest if OPEN.search(l)]}

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("--scripts", default=os.path.dirname(os.path.abspath(__file__))); ap.add_argument("--out", required=True); ap.add_argument("--sorted", action="store_true"); ap.add_argument("--set"); ap.add_argument("protocols", nargs="*")
    a = ap.parse_args(); sys.path.insert(0, os.path.abspath(a.scripts)); import rate_protocols as P
    out = {}
    if a.set:
        key, book = (json.load(open(f"{a.set}/{n}.json")) for n in ("key", "ratings"))
        for mode in book:
            for name, r in book[mode].items():
                if r["from"]: out[f"{mode}/{name}"] = {"arm": key[name]["arm"], **shown(P, json.load(open(f"{a.set}/{r['from']}/work/{key[name]['pmid']}/sorted.json")))}
        if not out: sys.exit("no rating in this set")
        for arm in sorted({r["arm"] for r in out.values()}):
            L = [r for r in out.values() if r["arm"] == arm]; print(f"{arm}: {len(L)} ratings, {sum(r['words_shown'] for r in L)} words shown, {sum(r['words_in_no_field'] for r in L)} in no field, open points shown {sum(len(r['open_points_shown']) for r in L)}, in no field {sum(len(r['open_points_in_no_field']) for r in L)}, labels in no field {sum(len(r['labels_in_no_field']) for r in L)}")
        json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False); return
    if not a.protocols: sys.exit("give at least one NAME=FILE, or --set")
    for x in a.protocols:
        name, _, path = x.partition("=")
        if not path or not os.path.exists(path): sys.exit(f"{x}: give NAME=FILE of a file that exists")
        out[name] = shown(P, json.load(open(path, encoding="utf-8"))) if a.sorted else report(P, open(path, encoding="utf-8").read())
    json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False)
    f = ("words_shown", "words_in_no_field") if a.sorted else ("words_before", "words_after"); print(len(out), "protocols read;", ", ".join(f"{sum(r[k] for r in out.values())} {k.replace('_', ' ')}" for k in f))

if __name__ == "__main__": main()
