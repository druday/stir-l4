"""Merge v4 for the concept-strand ensemble (deterministic; from the verified design review of 2026-12-22).

Changes from v3:
- Terms are canonicalised before voting (field tags mapped to short forms, quotes around one tagged word removed,
  spaces trimmed); support is the number of distinct readers proposing the canonical term.
- Every term is wrapped in parentheses inside its block.
- PubMed failures after retries stop the merge instead of returning 0.
- Reader JSON is validated: blocks keyed by concept id or name, lists or a single OR string; test sets as dicts or
  plain PMIDs; per-reader accepted counts are logged.
- Selection: core terms (>= 70% of readers) and frame members are always kept; each chosen MeSH heading is paired with
  its own text word when a reader proposed it; greedy on the development set; then backward elimination removes any
  non-core, non-member term whose development records are all found by the other chosen terms of the block.
- Consensus terms are added only if they add <= 10% to the FINAL ANDed string (marginal cost in context).
- A block is never empty; a 'design' value such as 'null' or 'none' is treated as no design.
- Saturation: Chao1 estimate of the reference-set size from how many readers found each record.
- The judges are not given the validation records.
"""
import hashlib, json, math, re

TAGS = {"mesh terms": "mh", "mesh": "mh", "majr": "majr", "mesh major topic": "majr", "title/abstract": "tiab",
        "title": "ti", "pharmacological action": "pa", "publication type": "pt", "text word": "tw", "all fields": "all",
        "mesh:noexp": "mh:noexp", "mh": "mh", "tiab": "tiab", "ti": "ti", "pa": "pa", "pt": "pt", "tw": "tw"}

def canon(t):
    t = re.sub(r"\s+", " ", t.strip())
    t = re.sub(r"\[([^\]]+)\]", lambda m: "[" + TAGS.get(m.group(1).strip().lower(), m.group(1).strip().lower()) + "]", t)
    m = re.fullmatch(r'"([^"\s]+)"(\[[^\]]+\])', t)  # "Exercise"[mh] -> Exercise[mh]
    if m: t = m.group(1) + m.group(2)
    t = re.sub(r'"\s+', '"', re.sub(r'\s+"', '"', t)) if t.count('"') == 2 and t.startswith('"') else t
    return t

def key(t): return canon(t).lower()

def is_design(v): return bool(v) and str(v).strip().lower() not in ("null", "none", "no", "not restricted", "not specified", "false")

def reader_terms(r, frame, log, i):
    ids = [c["id"] for c in frame["concepts"]]; names = {c["name"].lower(): c["id"] for c in frame["concepts"]}
    blocks = r.get("blocks") if isinstance(r, dict) else None
    out = {}
    if isinstance(blocks, dict):
        for k, v in blocks.items():
            cid = k if k in ids else names.get(str(k).lower())
            if not cid: continue
            if isinstance(v, str): v = [x.strip() for x in re.split(r"\s+OR\s+", v.strip().strip("()")) if x.strip()]
            out[cid] = [x for x in v if isinstance(x, str) and len(x.strip()) > 1]
    ts = []
    for x in (r.get("test_set", []) if isinstance(r, dict) else []):
        p = str(x.get("pmid", "") if isinstance(x, dict) else x).strip()
        if re.fullmatch(r"\d+", p): ts.append(p)
    log(f"reader {i}: " + ", ".join(f"{c} {len(out.get(c, []))} terms" for c in ids) + f", {len(ts)} test PMIDs")
    return out, ts

def split(T):
    val = [t for t in T if int(hashlib.sha256(t.encode()).hexdigest(), 16) % 3 == 0]
    return [t for t in T if t not in val], val

def chao1(counts):
    f1 = sum(1 for c in counts.values() if c == 1); f2 = sum(1 for c in counts.values() if c == 2)
    n = len(counts); est = n + (f1 * f1 / (2 * f2) if f2 else f1 * (f1 - 1) / 2)
    return {"observed": n, "singletons": f1, "doubletons": f2, "chao1": round(est, 1), "share_observed": round(n / est, 2) if est else None}

def merge4(frame, readers, pm, log, design_filter):
    ids = [c["id"] for c in frame["concepts"]]; N = len(readers)
    parsed = [reader_terms(r, frame, log, i + 1) for i, r in enumerate(readers)]
    found_by = {}
    for _, ts in parsed:
        for p in set(ts): found_by[p] = found_by.get(p, 0) + 1
    T = pm.primary(sorted(found_by)); dev, val = split(T)
    sat = chao1({p: found_by[p] for p in T})
    log(f"pooled test set {len(T)} primary records (dev {len(dev)}, val {len(val)}); saturation {sat}")
    members = {key(m) for c in frame["concepts"] for m in (c.get("members") or []) + (c.get("headings") or [])}
    core_n = math.ceil(0.7 * N)
    out = {"pooled_test_set": T, "development": dev, "validation": val, "saturation": sat, "blocks": {}, "stats": {}}
    rows_by = {}
    for cid in ids:
        sup = {}
        for ri, (bl, _) in enumerate(parsed):
            for t in bl.get(cid, []):
                k = key(t); sup.setdefault(k, {"term": canon(t), "readers": set()})["readers"].add(ri)
        rows = []
        for k, s in sup.items():
            r = pm.es(s["term"]); w = r.get("warninglist", {}) or {}
            v = len(s["readers"])
            if r.get("errorlist") or w.get("quotedphrasesnotfound"):
                rows.append({"term": s["term"], "votes": v, "dropped": "PubMed error", "pubmed": r.get("errorlist") or w}); continue
            n = int(r["count"])
            if n == 0: rows.append({"term": s["term"], "votes": v, "records": 0, "dropped": "no records"}); continue
            h = pm.hits(s["term"], T)
            bare = re.sub(r"\[[^\]]+\]$", "", s["term"]).strip('"').lower()
            rows.append({"term": s["term"], "votes": v, "records": n, "dev": sorted(h & set(dev)), "val": sorted(h & set(val)),
                         "member": bare in {re.sub(r"\[[^\]]+\]$", "", m).strip('"') for m in members}, "warnings": w or None})
        live = [x for x in rows if "dropped" not in x]
        chosen = []
        def pick(x, why):
            if x not in chosen: chosen.append(x); x["chosen"] = why
        for x in live:
            if x["votes"] >= core_n: pick(x, f"core term ({x['votes']} of {N} readers)")
            elif x["member"]: pick(x, "member or heading named in the frame")
        covered = set().union(*[set(x["dev"]) for x in chosen]) if chosen else set()
        while True:
            best = max((x for x in live if x not in chosen and set(x["dev"]) - covered),
                       key=lambda x: (len(set(x["dev"]) - covered) / math.log10(x["records"] + 10), x["votes"]), default=None)
            if not best: break
            pick(best, "greedy (development set)"); covered |= set(best["dev"])
        # pair each chosen heading with its own text word, when a reader proposed it
        for x in list(chosen):
            m = re.fullmatch(r'"?([^"\[]+)"?\[mh(?::noexp)?\]', x["term"], re.I)
            if m:
                for y in live:
                    if y not in chosen and re.fullmatch(r'"?' + re.escape(m.group(1).strip()) + r'"?\[tiab\]', y["term"], re.I):
                        pick(y, "text word of a chosen heading")
        # backward elimination of redundant non-core, non-member terms
        for x in sorted([x for x in chosen if x["chosen"].startswith("greedy")], key=lambda x: -x["records"]):
            others = set().union(*[set(y["dev"]) for y in chosen if y is not x]) if len(chosen) > 1 else set()
            if set(x["dev"]) <= others: chosen.remove(x); x["chosen"] = None; x["removed"] = "redundant: its development records are found by other chosen terms"
        if not chosen and live:
            pick(max(live, key=lambda x: (x["votes"], len(x["dev"]))), "fallback: highest-supported term")
        rows_by[cid] = (rows, chosen)
    bq = lambda xs: "(" + " OR ".join(f"({x['term']})" for x in xs) + ")"
    def string(): return " AND ".join(bq(rows_by[c][1]) for c in ids) + (f" AND {design_filter}" if design_filter else "")
    total = pm.count(string())
    # consensus terms by marginal cost in the final string
    for cid in ids:
        rows, chosen = rows_by[cid]
        for x in sorted((x for x in rows if "dropped" not in x and x not in chosen and x["votes"] >= max(2, math.ceil(N * 4 / 7))), key=lambda x: x["records"]):
            chosen.append(x); n2 = pm.count(string())
            if n2 <= total * 1.10: x["chosen"] = f"consensus ({x['votes']} of {N}), adds {n2 - total} to the final string"; total = n2
            else: chosen.remove(x); x["not_chosen"] = f"consensus term would add {n2 - total} to the final string"
    for cid in ids:
        rows, chosen = rows_by[cid]; b = bq(chosen); bh = pm.hits(b, T)
        out["blocks"][cid] = b
        out["stats"][cid] = {"terms": rows, "block_records": pm.count(b), "dev_found": len(bh & set(dev)), "val_found": len(bh & set(val)),
                             "val_missed": sorted(set(val) - bh)}
        log(f"concept {cid}: {len(chosen)} of {len(rows)} terms, {out['stats'][cid]['block_records']} records, dev {len(bh & set(dev))}/{len(dev)}, val {len(bh & set(val))}/{len(val)}")
    q = string(); h = pm.hits(q, T)
    assert all(rows_by[c][1] for c in ids), "empty block"
    out.update(string=q, records=pm.count(q), dev_found=len(h & set(dev)), val_found=len(h & set(val)), design_filter=bool(design_filter))
    for x in [x for c in ids for x in rows_by[c][0]]:
        x.pop("readers", None)
    return out
