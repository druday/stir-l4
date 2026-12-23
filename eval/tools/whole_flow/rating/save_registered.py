"""Turn PROSPERO pages that were read in the browser into one file per review: registered/<pmid>.json.
The page text is taken word for word from the session records given as arguments (JSON lines). Only planning fields are kept: names,
contacts, funding and dates are left out. versions.json says which version counts: the one in force at the review's last search (the first
one where none is that old); two records whose version of that date was rewritten after the work count with the version before.
Usage: python3 save_registered.py versions.json SESSION.jsonl ..."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); EX = f"{H}/../data/extraction"
FIELDS = ["Review title", "Review objectives", "Keywords", "Searches", "Study design", "Condition or domain being studied", "Population",
          "Intervention(s) or exposure(s)", "Comparator(s) or control(s)", "Context", "Main outcomes", "Additional outcomes", "Measures of effect",
          "Data extraction (selection and coding)", "Risk of bias (quality) assessment", "Strategy for data synthesis", "Analysis of subgroups or subsets"]
HEAD = re.compile(r"^[A-Z][A-Z ,()]{8,}$")
def parse(text):
    out, cur, last = {}, None, None
    for raw in text.split("\n"):
        line = raw.strip(); name = re.sub(r"\s+\d+ changes?$", "", line)
        if name in FIELDS:
            cur = f"Measures of effect: {last.lower()}" if name == "Measures of effect" else name
            if name in ("Main outcomes", "Additional outcomes"): last = name
            out[cur] = []
        elif HEAD.match(line): cur = None
        elif cur: out[cur].append(line)
    return {k: re.sub(r"\n{3,}", "\n\n", "\n".join(v)).strip() for k, v in out.items()}
def strings(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for v in x.values(): yield from strings(v)
    elif isinstance(x, list):
        for v in x: yield from strings(v)
pages = {}                                                             # "/PROSPERO/view/CRD.../1/3" -> page text; the address stands in the page's own first line, or in the navigation before it
for f in sys.argv[2:]:
    for l in open(f, encoding="utf-8"):
        if "PROSPERO/view/CRD" not in l or "ELIGIBILITY CRITERIA" not in l: continue
        here = None
        for s in strings(json.loads(l)):
            for part in re.split(r"(?=navigated to https)", s):
                m = re.search(r"/PROSPERO/view/CRD\d+(?:/\d+/\d+)?", part); here = m.group(0) if m else here
                for j in re.finditer(r'\[(?:javascript_tool:)?javascript_exec\]\s*(?=")', part):
                    try: t, _ = json.JSONDecoder().raw_decode(part[j.end():])
                    except ValueError: continue
                    if not isinstance(t, str) or "ELIGIBILITY CRITERIA" not in t: continue
                    own = re.match(r"/PROSPERO/view/CRD\d+(?:/\d+/\d+)?(?=\n)", t); pages[own.group(0) if own else here] = t
norm = lambda s: re.sub(r"\W+", "", s).lower()
for x in json.load(open(sys.argv[1])):
    p, c, use = x["pmid"], x["crd"], x["use"]; base = f"/PROSPERO/view/{c}"
    path = base if use == x["latest"] else base + "/" + use.replace(".", "/")
    if path not in pages: print(p, c, "NOT READ", path, [k for k in pages if c in k]); continue
    t = pages[path].split("Review team members")[0]; f = parse(t)
    if use != x["latest"]: assert f"This is version {use} which is not the latest" in t, (p, use)
    old = {**json.load(open(f"{EX}/{p}/input_packet.json"))["fields"], **json.load(open(f"{EX}/{p}/withheld.json"))["fields"]}
    f["Review title"] = f.get("Review title", "").split("\n\nOriginal language title")[0].strip()
    for k in ("Review title", "Review objectives"): f[k] = f.get(k) or old.get(k, "")
    diff = [k for k in old if k in f and norm(old[k]) != norm(f[k])]
    json.dump({"pmid": p, "crd": c, "source": "https://www.crd.york.ac.uk" + path, "read": "2026-12-23", "version": use, "version_date": x["use_date"], "latest_version": x["latest"],
               "why_this_version": x.get("why", "in force at the review's last search"), "differs_from_latest_in": diff if use != x["latest"] else [], "fields": f}, open(f"{H}/registered/{p}.json", "w"), indent=1, ensure_ascii=False)
    print(p, use, "of", x["latest"], len(f), "| missing:", [k for k in FIELDS if k != "Measures of effect" and k not in f], "| differs:", diff if use != x["latest"] else [d for d in diff] and ("CHECK", diff))
