"""Step 8 builder v6: from the merged reader terms to the final PubMed string (rules frozen 2026-12-22, before group 3).

Inputs: a strand run (frame.json, readers.json, merge_v4_diag.json, marginal_v4.json) and the narrowing elements an
agent proposed from the protocol (optional.json). Everything here is code; it uses only the packet, the frame and the
records the readers found, never the review's own search, its included studies or its size.

R1 Narrowing. An element is ANDed on only if it cuts >= 30% of the records, loses <= 5% of the development records, and
   loses at most max(1, floor(5%)) of the development records the readers found by citation routes (n >= 20 needed).
   Keyword-found records share the packet's words, so they cannot show what such an element loses. The humans limit is
   exempt from the citation test.
R4 Design. If no design filter or design element is in, one fixed generic observational-design block is tested on every
   review under the same rule.
R2 Pruning protects the concept's anchor (chosen MeSH heading whose name best matches the concept name, one per
   alternative of 'X or Y'; ties: more votes, then fewer records) and chosen text words that appear in the packet.
R3 A text word whose marginal cost is under FLOOR of the merged string is kept without a test. Headings are always tested.
   FLOOR = 1% (a recall-versus-size setting); 1/development records found is written beside it as the 'devfloor' variant.

Usage: python3 step8_v6.py PMID RUN_LABEL ELEMENTS_LABEL OUT_LABEL
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R, run_strands as S

MIN_CUT, MAX_LOSS, MIN_CIT, FLOOR, LONG = 0.30, 0.05, 20, 0.01, 6000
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
        return s2, n, ok, {"id": e["id"], "kind": e["kind"], "cut": round(cut, 3), "dev_lost": f"{lost}/{len(d0)}", "citation_dev_lost": f"{cl}/{len(c0)}", "added": ok}
    sfx, nq, decisions, kinds = "", n0, [], set()
    order = []
    for e in els:
        if not (e.get("block") or e.get("kind") == "humans"): continue
        t = trial("", e, n0)
        if t: order.append((t[1], e))
        else: decisions.append({"id": e["id"], "kind": e["kind"], "added": False, "error": "PubMed error"})
    seq = [e for _, e in sorted(order, key=lambda z: z[0])] + [{"id": "OBS", "kind": "design", "block": D_OBS}]
    for e in seq:
        if e["id"] == "OBS" and (design or "design" in kinds): continue
        t = trial(sfx, e, nq)
        if not t: continue
        decisions.append(t[3]); log(f"narrowing {t[3]}")
        if t[2]: sfx, nq = t[0], t[1]; kinds.add(e["kind"])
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
    # R2 + R3: pruning on stored per-term hits (OR and AND of blocks are set operations on the test records)
    S_ = pm.hits(f"all[sb]{design}{sfx}", T) if (design or sfx) else set(T)
    def ev(cur):
        s = set(S_)
        for c in ids: s &= set().union(*[hitsof[c][t] for t in cur[c]])
        return s
    def prune(floor):
        cur = {c: list(v) for c, v in chosen.items()}; keep = ev(cur) & dev; held = 0
        for r in mg["terms"]:
            c, t = r["concept"], r["term"]
            if t not in cur[c] or len(cur[c]) == 1 or t in prot: continue
            if not HEAD.search(t) and r["delta_records"] < floor * mg["total"]: held += 1; continue
            tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]
            if keep <= ev(tr): cur = tr
        return cur, held
    for name, floor in ((label, FLOOR), (label + "_devfloor", 1 / max(1, len(d0)))):
        cur, held = prune(floor); q = string(cur, sfx); n = pm.count(q); h = pm.hits(q, T); od = f"{R.EV}/runs/{pmid}/{name}"; os.makedirs(od, exist_ok=True)
        res = {"merged_records": n0, "narrowed_records": nq, "records": n, "dev": f"{len(h & dev)}/{len(dev)}", "val": f"{len(h & val)}/{len(val)}",
               "floor": floor, "held_by_floor": held, "terms": {c: len(cur[c]) for c in ids}, "length": len(q), "too_long": len(q) > LONG,
               "decisions": decisions, "anchors": anchors, "protected": sorted(prot), "saturation": m.get("saturation"), "string": q}
        json.dump(res, open(f"{od}/step8_v6.json", "w"), indent=1)
        open(f"{od}/final_plan.txt", "w").write("STIR-L4 Step 8 builder v6\n```\n" + q + "\n```\n")
        R.manifest(od, {"pmid": pmid, "mode": "step 8 builder v6", "label": name, "strands": run, "elements": el_label, "ended": R.now(),
                        "script_sha256": R.sha(os.path.abspath(__file__))})
        log(f"{name}: {n0} -> {nq} -> {n} records, dev {res['dev']}, val {res['val']}, {len(q)} characters")

if __name__ == "__main__":
    main()
