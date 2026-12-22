"""Step 8 builder v7: from the merged reader terms to the final PubMed string (rules frozen 2026-12-22, before group 4 was scored).

Inputs: a strand run (frame.json, readers.json, merge_v4_diag.json, marginal_v4.json) and the narrowing elements an
agent proposed from the protocol (optional.json). Everything here is code; it uses only the packet, the frame and the
records the readers found, never the review's own search, its included studies or its size.

R1 to R4 are v6, unchanged (narrowing at 30% cut / 5% loss with the citation test; the fixed observational-design block;
anchors and packet words protected; text words under 1% of the merged string not tested). Three size rules are added:

R5 One form per term. A term chosen both quoted and unquoted ("Heading"[mh] and Heading[mh]) is one term. In v6 each
   form hid the other's cost (stored marginal 0), so the pair was tested last and one form survived on whatever
   development record it then held alone. Here the forms are merged (only when their records and test hits are equal),
   the survivor's true marginal cost in the merged string is measured, and pruning runs in descending cost as before.
R6 Evidence floor. A text word under the 1% floor is kept without a test only if it finds at least one record of the
   reader test set (development or validation). A floor-exempt word that finds none is dropped. The rule is switched
   off when the narrowed string finds fewer than MIN_EVID reader test records in all, because it then costs recall.
R7 Humans limit. When the protocol agent proposed it, it is added if it passes R1 as before, or if adding it loses no
   development record that the string still finds at that point. It stays exempt from the citation test. It is skipped
   when the clause is already in the string (the trial filter carries it).

Stated limits of these rules (from the review before the freeze):
- MIN_EVID = 40 was set on the 15 development reviews: with the test set cut to 20 and to 10 records, R6 lost 11 and 24
  of about 650 reference reports on six of them. Only one of the 15 falls under 40. Group 4 is its first unbiased test.
- R6 and its switch use the validation third of the reader test set, so 'val' in the output is no longer an untouched
  check of the string. Pruning itself still protects development records only.
- A humans limit added by R7 lowers the base against which a later element's cut is measured (by up to 2.4 points on
  the 15 development reviews; no decision changed).
- R6 treats every term without a heading tag as a text word, including [nm] terms.

Usage: python3 step8_v7.py PMID RUN_LABEL ELEMENTS_LABEL OUT_LABEL
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R, run_strands as S

MIN_CUT, MAX_LOSS, MIN_CIT, FLOOR, LONG, MIN_EVID = 0.30, 0.05, 20, 0.01, 6000, 40
HUMANS = " NOT (animals[mh] NOT humans[mh])"
D_OBS = ('("Epidemiologic Studies"[mh] OR "Registries"[mh] OR cohort*[tiab] OR "case control"[tiab] OR "follow up"[tiab] OR '
         '"followed up"[tiab] OR observational[tiab] OR longitudinal[tiab] OR prospective*[tiab] OR retrospective*[tiab] OR '
         '"cross sectional"[tiab] OR registr*[tiab] OR epidemiolog*[tiab])')
HEAD = re.compile(r"\[(mh|majr|pa|sh|mesh)", re.I)
CIT = re.compile(r"(^|[^a-z])(refs?|references?|citing|cited|citations?|similar|related|bibliograph\w*)([^a-z]|$)")
STOP = {"or", "and", "of", "the", "any", "in", "with", "a", "an", "to", "for"}

def stems(s): return {w[:6] for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP}
def heading(t):
    m = re.fullmatch(r'"?([^"\[]+)"?\[(mh|majr|pa)(:noexp)?\]', t, re.I); return m.group(1) if m else None

def in_packet(t, txt, words):
    if HEAD.search(t) or " AND " in t or " OR " in t: return False
    b = re.sub(r"\[[^\]]+\]$", "", t).strip().strip('"').lower()
    if not b: return False
    if " " in b or "-" in b:
        return re.search(r"\b" + r"[\s\-]".join(map(re.escape, re.split(r"[\s\-]+", b.rstrip("*")))) + (r"\w*" if b.endswith("*") else r"\b"), txt) is not None
    if b.endswith("*"): return len(b) >= 5 and any(w.startswith(b[:-1]) for w in words)
    return b in words

def nk(t): return t.replace('"', "").lower().strip()

def citation_records(readers):
    out = set()
    for r in readers:
        for t in (r.get("test_set") or []) if isinstance(r, dict) else []:
            if not isinstance(t, dict): continue
            k = str(t.get("route_type", "")).lower()
            if k == "citation" or (k not in ("citation", "search") and CIT.search(str(t.get("route", "")).lower().replace("_", " "))): out.add(str(t.get("pmid", "")).strip())
    return out

def main():
    pmid, run, el_label, label = sys.argv[1:5]
    d = f"{R.EV}/runs/{pmid}/{run}"; root = f"{R.EV}/runs/{pmid}/{label}"
    if os.path.exists(f"{root}/final_plan.txt"): sys.exit(f"{root} already has a run")
    os.makedirs(root, exist_ok=True)
    J = lambda f: json.load(open(f"{d}/{f}"))
    frame, m, mg = J("frame.json"), J("merge_v4_diag.json"), J("marginal_v4.json"); ids = [c["id"] for c in frame["concepts"]]
    cit = citation_records(J("readers.json"))
    els = json.load(open(f"{R.EV}/runs/{pmid}/{el_label}/optional.json"))["elements"]
    pm = S.PM(R.cap_date(pmid).replace("-", "/"), {pmid}); log = lambda s: print(f"[{R.now()}] {pmid} {s}", flush=True)
    design = f" AND {S.COCHRANE_RCT}" if m.get("design_filter") else ""
    chosen = {c: [x["term"] for x in m["stats"][c]["terms"] if x.get("chosen")] for c in ids}
    hitsof = {c: {x["term"]: set(x.get("dev", [])) | set(x.get("val", [])) for x in m["stats"][c]["terms"]} for c in ids}
    string = lambda cur, sfx: " AND ".join("(" + " OR ".join(f"({t})" for t in cur[c]) + ")" for c in ids) + design + sfx
    T = m["pooled_test_set"]; dev, val = set(m["development"]), set(m["validation"])
    # R1 and R4: narrowing
    n0 = pm.count(string(chosen, "")); d0 = pm.hits(string(chosen, ""), T) & dev; c0 = d0 & cit
    def trial(sfx, e, nq):
        s2 = sfx + (HUMANS if e["kind"] == "humans" else f" AND {e['block']}"); q = string(chosen, s2)
        if pm.es(q).get("errorlist"): return None
        n = pm.count(q); h = pm.hits(q, T); cut = 1 - n / nq if nq else 0; lost, cl = len(d0 - h), len(c0 - h)
        ok = cut >= MIN_CUT and lost <= MAX_LOSS * len(d0) and (e["kind"] == "humans" or (len(c0) >= MIN_CIT and cl <= max(1, int(MAX_LOSS * len(c0)))))
        rec = {"id": e["id"], "kind": e["kind"], "cut": round(cut, 3), "dev_lost": f"{lost}/{len(d0)}", "citation_dev_lost": f"{cl}/{len(c0)}"}
        if e["kind"] == "humans" and not ok and hq is not None:   # R7: no loss among the development records the string still finds
            now = len(hq - h); rec["dev_lost_now"] = f"{now}/{len(hq)}"; ok = bool(hq) and now == 0; rec["by"] = "R7" if ok else None
        rec["added"] = ok
        return s2, n, ok, rec, h & dev
    sfx, nq, decisions, kinds, hq = "", n0, [], set(), None
    order = []
    for e in els:
        if not (e.get("block") or e.get("kind") == "humans"): continue
        t = trial("", e, n0)
        if t: order.append((t[1], e))
        else: decisions.append({"id": e["id"], "kind": e["kind"], "added": False, "error": "PubMed error"})
    seq = [e for _, e in sorted(order, key=lambda z: z[0])] + [{"id": "OBS", "kind": "design", "block": D_OBS}]
    hq = set(d0)
    for e in seq:
        if e["id"] == "OBS" and (design or "design" in kinds): continue
        if e["kind"] == "humans" and HUMANS.strip() in (design + sfx):
            decisions.append({"id": e["id"], "kind": "humans", "added": False, "note": "already in the string"}); continue
        t = trial(sfx, e, nq)
        if not t: continue
        decisions.append(t[3]); log(f"narrowing {t[3]}")
        if t[2]: sfx, nq, hq = t[0], t[1], t[4]; kinds.add(e["kind"])
    # R2: protected terms
    f = json.load(open(f"{R.EV}/data/extraction/{pmid}/input_packet.json"))["fields"]
    txt = " ".join(f.get(k, "") or "" for k in ("Review title", "Review objectives", "Review question")).lower(); words = set(re.findall(r"[a-z][a-z\-]+", txt))
    prot, anchors = set(), {}
    for c in frame["concepts"]:
        ch = [x for x in m["stats"][c["id"]]["terms"] if x.get("chosen")]
        for alt in [a for a in re.split(r"\s+or\s+|/", c["name"]) if stems(a)]:
            z = [(round(len(stems(heading(x["term"])) & stems(alt)) / len(stems(heading(x["term"])) | stems(alt)), 3), x["votes"], -x["records"], x["term"])
                 for x in ch if heading(x["term"])]
            z = [y for y in z if y[0] > 0]
            if z: prot.add(max(z)[3]); anchors.setdefault(c["id"], []).append([alt, max(z)[3], max(z)[0]])
            else: anchors.setdefault(c["id"], []).append([alt, None, 0])
        prot |= {x["term"] for x in ch if in_packet(x["term"], txt, words)}
    # R5: one form per term, with the survivor's true marginal cost in the merged string
    recs = {c: {x["term"]: x.get("records") for x in m["stats"][c]["terms"]} for c in ids}
    cost = {(r["concept"], r["term"]): r["delta_records"] for r in mg["terms"]}
    base = [(r["concept"], r["term"]) for r in mg["terms"]]
    merged, pairs = {c: list(v) for c, v in chosen.items()}, []
    for c in ids:
        g = {}
        for t in chosen[c]: g.setdefault(nk(t), []).append(t)
        for v in g.values():
            if len(v) < 2: continue
            rep = next((t for t in v if t in prot), v[0])
            eq = [t for t in v if hitsof[c][t] == hitsof[c][rep] and recs[c][t] == recs[c][rep]]
            if len(eq) < 2: continue
            merged[c] = [t for t in merged[c] if t not in eq or t == rep]; pairs.append([c, rep, [t for t in eq if t != rep], None])
    for p in pairs:
        c, t = p[0], p[1]
        if t in prot or len(merged[c]) == 1: continue
        tr = dict(merged); tr[c] = [y for y in merged[c] if y != t]; cost[(c, t)] = p[3] = max(0, n0 - pm.count(string(tr, "")))
    seen = set(base)
    for c in ids:
        for t in merged[c]:
            cost.setdefault((c, t), 0)
            if (c, t) not in seen: base.append((c, t)); seen.add((c, t))
    order = sorted([z for z in base if z[1] in merged[z[0]]], key=lambda z: -cost[z])   # stable: ties keep the stored order
    log(f"R5: {len(pairs)} duplicate forms merged")
    # R2 + R3 + R6: pruning on stored per-term hits (OR and AND of blocks are set operations on the test records)
    S_ = pm.hits(f"all[sb]{design}{sfx}", T) if (design or sfx) else set(T)
    def ev(cur):
        s = set(S_)
        for c in ids: s &= set().union(*[hitsof[c][t] for t in cur[c]])
        return s
    floor = FLOOR * mg["total"]; cur = {c: list(v) for c, v in merged.items()}
    evid = ev(cur); r6 = len(evid) >= MIN_EVID; noev = []; held = 0
    if r6:   # R6: no free ride for a floor-exempt word that found no reader test record
        for c in ids:
            for t in list(cur[c]):
                if t in prot or HEAD.search(t) or cost[(c, t)] >= floor or len(cur[c]) == 1: continue
                if not hitsof[c][t]: cur[c].remove(t); noev.append([c, t])
    keep = ev(cur) & dev
    for c, t in order:
        if t not in cur[c] or len(cur[c]) == 1 or t in prot: continue
        if not HEAD.search(t) and cost[(c, t)] < floor: held += 1; continue
        tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]
        if keep <= ev(tr): cur = tr
    q = string(cur, sfx); n = pm.count(q); h = pm.hits(q, T)
    res = {"merged_records": n0, "narrowed_records": nq, "records": n, "dev": f"{len(h & dev)}/{len(dev)}", "val": f"{len(h & val)}/{len(val)}",
           "floor": FLOOR, "held_by_floor": held, "duplicate_forms_merged": len(pairs), "test_records_found_by_narrowed_string": len(evid),
           "evidence_floor_on": r6, "dropped_no_evidence": len(noev), "terms": {c: len(cur[c]) for c in ids}, "length": len(q), "too_long": len(q) > LONG,
           "decisions": decisions, "anchors": anchors, "protected": sorted(prot), "saturation": m.get("saturation"), "string": q,
           "merged_forms": pairs, "words_dropped_no_evidence": noev, "test_order": [[c, t, cost[(c, t)]] for c, t in order]}
    json.dump(res, open(f"{root}/step8_v7.json", "w"), indent=1)
    open(f"{root}/final_plan.txt", "w").write("STIR-L4 Step 8 builder v7\n```\n" + q + "\n```\n")
    R.manifest(root, {"pmid": pmid, "mode": "step 8 builder v7", "label": label, "strands": run, "elements": el_label, "ended": R.now(),
                      "script_sha256": R.sha(os.path.abspath(__file__))})
    log(f"{label}: {n0} -> {nq} -> {n} records, dev {res['dev']}, val {res['val']}, {len(q)} characters; pairs {len(pairs)}, no-evidence words dropped {len(noev)} (R6 {'on' if r6 else 'off'})")

if __name__ == "__main__":
    main()
