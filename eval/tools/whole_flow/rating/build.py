"""Build page/protocols.json from the registered protocols, the protocols of STIR-L4 and the AI comparison.
registered/<pmid>.json (save_registered.py); stirl4/<pmid>.json {"note", "preview", "fields": {id: {"status", "text"}}};
ai/<pmid>.json {"readers": [{"fields": [...]}, {...}], "settled": [...]}. A review without the last two shows the registered text only.
Usage: python3 build.py"""
import glob, json, os
H = os.path.dirname(os.path.abspath(__file__)); EX = f"{H}/../data/extraction"
TEN = "31981539 32404325 32437700 33591983 39724371 40040862 41140449 41171824 42161415 42360746".split()   # random.Random(20261223).sample(sorted(50 training reviews), 10)
F = [("title", "Review title", 1), ("condition", "Condition or domain being studied", 1), ("context", "Context", 1), ("objectives", "Review objectives", 1), ("design", "Study design", 0),
     ("population", "Population", 0), ("intervention", "Intervention(s) or exposure(s)", 0), ("comparator", "Comparator(s) or control(s)", 0), ("main_outcomes", "Main outcomes", 0),
     ("additional_outcomes", "Additional outcomes", 0), ("measures", "Measures of effect", 0), ("searches", "Searches", 0), ("extraction", "Data extraction (selection and coding)", 0),
     ("rob", "Risk of bias (quality) assessment", 0), ("synthesis", "Strategy for data synthesis", 0), ("subgroups", "Analysis of subgroups or subsets", 0)]
read = lambda p: json.load(open(p)) if os.path.exists(p) else None
out, bad = [], []
for p in ["39513185"] + TEN:
    r = read(f"{H}/registered/{p}.json"); s = read(f"{H}/stirl4/{p}.json") or {}; a = read(f"{H}/ai/{p}.json"); g = r["fields"]
    q = read(f"{EX}/{p}/ai_extraction.json")["review"]["review_question_type"]; fs = []
    for i, name, given in F:
        x, y = g.get("Measures of effect: main outcomes", ""), g.get("Measures of effect: additional outcomes", "")
        text = (f"Main outcomes: {x}\n\nAdditional outcomes: {y}" if x and y and x != y else x or y) if i == "measures" else g.get(name, "")
        if i == "context" and not text: continue
        t = (s.get("fields") or {}).get(i, {}); f = {"id": i, "name": name, "given": bool(given), "registered": text, "stirl4": t.get("text", ""), "status": t.get("status", "")}
        if a and not given:
            pick = lambda L: next((z for z in L if z["id"] == i), None); m = pick(a["settled"])
            if m:
                f["ai"] = {"settled": m, "readers": [{k: z[k] for k in ("score", "line", "relation")} if (z := pick(R["fields"])) else None for R in a["readers"]]}
                bad += [(p, i, k, w) for k, body in (("marks_registered", text), ("marks_stirl4", f["stirl4"])) for w in m[k] if w not in body]
        fs.append(f)
    note = s.get("note") or ("The authors changed the methods after they registered. The latest version is shown." if p == "42161415" else "")
    out.append({"pmid": p, "crd": r["crd"], "url": r["source"], "title": g["Review title"], "type": q, "preview": p not in TEN, "place": TEN.index(p) + 1 if p in TEN else 0, "note": note, "fields": fs})
open(f"{H}/page/protocols.json", "w").write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n]\n")
print(len(out), "reviews;", sum(bool(f.get("ai")) for x in out for f in x["fields"]), "fields compared; passages not found in the text:", len(bad)); [print(b) for b in bad]
