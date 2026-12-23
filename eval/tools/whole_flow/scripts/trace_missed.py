"""Where the reference reports of a review are lost, for every string of a batch: merged reader blocks -> after the limits -> built string -> certified string,
and which line of the final string shuts each missed report out. PubMed only, no model call.
Usage: python3 trace_missed.py WORKCOPY PMID LABEL...      LABEL = a whole conversation (strings B and C) or a builder fed with the protocol summary (string A)"""
import glob, json, os, re, sys, xml.etree.ElementTree as ET
W, p, labels = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
sys.path.insert(0, f"{W}/scripts"); os.chdir(f"{W}/scripts")
import run_stirl4 as R, run_strands as S
def split_top(q):
    parts, depth, cur, op, i, quote = [], 0, "", "AND", 0, False
    while i < len(q):
        ch = q[i]
        if ch == '"': quote = not quote
        if not quote:
            if ch == "(": depth += 1
            if ch == ")": depth -= 1
            m = re.match(r"\s*\b(AND|NOT|OR)\b\s+", q[i:]) if depth == 0 and (i == 0 or q[i - 1] in ") \n]\"") else None
            if m and cur.strip(): parts.append((op, cur.strip())); op = m.group(1); cur = ""; i += m.end(); continue
        cur += ch; i += 1
    parts.append((op, cur.strip())); return parts
def fence(f): return max([x.strip() for x in re.findall(r"```\w*\n(.*?)```", open(f).read(), re.S)] or [""], key=len)
def one(root, pat):
    h = glob.glob(f"{root}/{pat}"); return h[0] if h else None
s = json.load(open(f"{W}/runs/{p}/scores.json")); arms = s["arms"]; bench = s.get("size_benchmark")
inc = sorted({r["pmid"] for r in json.load(open(f"{W}/data/extraction/{p}/pubmed_matches.json"))["reports"] if r.get("pmid")})
ref = set(inc) - set(arms["executed"]["missed"]); hide = {p}
for l in labels:
    f = f"{W}/runs/{p}/{l}/manifest.json"
    if os.path.exists(f): hide |= set(json.load(open(f)).get("blocked_pmids") or [])
pm = S.PM(R.cap_date(p).replace("-", "/"), hide); allmiss = {}
print(f"===== {p} | benchmark {bench} | included in PubMed {len(inc)} | reference {len(ref)}")
for l in labels:
    d = f"{W}/runs/{p}/{l}"; br = f"{d}/builder_root/runs/{p}"; strings = []
    m = one(br, "strands*_merged/final_plan.txt"); b = one(br, "ensemble_v*/final_plan.txt"); j = one(br, "ensemble_v*/step8_v*.json")
    if j:
        v = json.load(open(j)); print(f"-- {l}: records merged {v.get('merged_records')} > after the limits {v.get('narrowed_records')} > built {v.get('records')} | test records found: development {v.get('dev')}, validation {v.get('val')}")
        for t in ("concept_lines", "limits", "decisions"):
            if isinstance(v.get(t), list) and v[t]: print(f"   {t}: " + json.dumps(v[t])[:900]); break
    if m: strings.append(("merged reader blocks", fence(m)))
    if b: strings.append(("built", fence(b)))
    if os.path.exists(f"{d}/string_check.json") or not b: strings.append(("certified" if os.path.exists(f"{d}/string_check.json") else "string", fence(f"{d}/final_plan.txt")))
    for name, q in strings:
        if not q: continue
        while q.startswith("(") and q.endswith(")") and len(split_top(q)) == 1: q = q[1:-1].strip()
        found = set(pm.hits(q, inc)); miss = sorted(ref - found); n = pm.count(q)
        print(f"   {name}: {n} records" + (f" = {n / bench:.2f}x" if bench else "") + f", reference {len(found & ref)}/{len(ref)}, included {len(found)}/{len(inc)}")
        if name == "merged reader blocks": continue
        parts = split_top(q); out = {}
        for k, (op, part) in enumerate(parts): h = set(pm.hits(part, sorted(ref))); out[k] = (ref - h) if op != "NOT" else h
        for k, (op, part) in enumerate(parts):
            alone = [x for x in miss if x in out[k] and not any(x in out[i] for i in out if i != k)]
            print(f"      {op:3s} {pm.count(part):>9} records | shuts out {len(out[k]):>3} of {len(ref)}, {len(alone):>3} by itself | {re.sub(chr(10), ' ', part)[:140]}")
        for x in miss: allmiss.setdefault(x, []).append(f"{l} {name}: lines " + ",".join(str(k + 1) for k in out if x in out[k]))
if allmiss:
    ids = sorted(allmiss)[:60]; T = {}
    import eutils as E
    for k in range(0, len(ids), 40):
        for a in ET.fromstring(E.efetch_xml(ids[k:k + 40])).iter("PubmedArticle"):
            T[a.findtext(".//PMID")] = (a.findtext(".//PubDate/Year") or (a.findtext(".//PubDate/MedlineDate") or "")[:4], "".join(a.find(".//ArticleTitle").itertext())[:170], len(list(a.iter("MeshHeading"))), len("".join(x.text or "" for x in a.iter("AbstractText"))), [x.text for x in a.iter("PublicationType")][:4])
    print(f"-- missed reference reports ({len(allmiss)}" + (", the first 60 shown" if len(allmiss) > 60 else "") + ")")
    for x in ids: y = T.get(x, ("?",) * 5); print(f"   {x} {y[0]} | {y[1]} | MeSH terms {y[2]}, abstract {y[3]} characters, {y[4]}"); [print("        ", z) for z in allmiss[x]]
