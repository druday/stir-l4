"""Step 8 builder v8: from the merged reader terms to the final PubMed string (v7 plus the rules R8-1 to R8-5, each behind a switch).

FROZEN 22 December 2026: version 8 is --rules frozen, that is r82,r83,r84,r85 with the default settings. r81 failed its
acceptance criteria on the training reviews and is off; its code stays here so that the tested arms can be rebuilt.

Inputs: a strand run (frame.json, readers.json, merge_v4_diag.json, marginal_v4.json) and the narrowing elements an
agent proposed from the protocol (optional.json). Everything here is code; it uses only the packet, the frame and the
records the readers found, never the review's own search, its included studies or its size. The PubMed date cap (the
review's last search date) is read from the manifests of the elements run and the strand run, where those runs
stored it; the review's extraction files are not opened.

R1 to R7 are v7, unchanged (see step8_v7.py). With no rule switched on, this script makes exactly the decisions of v7.
R8-1 to R8-4 were designed on 25 training reviews of groups 1 to 5, after their v7 strings had been scored and
diagnosed; R8-5 was added after the 26th (32544153) was scored, and was prompted by it. Results on those 26 reviews are
not an unbiased test of any of these rules; only reviews that were held out can test them.

R8-1 Pruning on fresh costs, repeated (size). After the v7 pruning pass, the cost of every unprotected term is measured
   again as the records the current string loses without it; every heading, and every text word whose cost is at least
   the floor, is tested costliest first and removed when the string still finds every reader test record (development
   and validation) it found after the v7 pass. The pass is repeated on fresh costs until one removes nothing; the floor
   is max(1% of N, N/E), with N the records of the current string and E the reader test records it finds (--floor one
   = 1% of N, 2ne = max(1% of N, 2N/E); --evidence dev protects development records only; --evidence-share 0.5 is
   the stress check with the reader test set of this rule cut to half).
R8-2 A text anchor for each concept (recall). A reader who proposed a broader term counts as a supporter of every
   narrower reader term nested in it, and for each concept the text term supported by at least ceil(0.7 n) readers (5
   of 7) that finds the most reader test records is added to the block when the merge did not choose it. The term is
   protected in pruning when all readers support it and it alone finds at least 90% of the test records its block finds.
   Nested means nested by wording (the same words under a shorter truncation, or a phrase that contains the broader
   word or phrase), or that the broader term finds all of the narrower term's reader test records and at least 90% of
   its records (one PubMed count). Among terms that find the same number of test records, a term the merge chose goes
   first, then the term with fewer records. The test records are development and validation records together.
R8-3 One design restriction, and it is tested (recall). When the frame sets a trial design, the fixed trial filter is
   tested: if it loses more than 5% of the development records that the concept blocks find, it is replaced once by the
   completed form (random*[tiab] in place of randomized[tiab] and randomly[tiab]; trial[tiab] in place of trial[ti]).
   While the trial filter is on, no narrowing element of kind "design" is tested or added.
R8-4 Heading cover does not remove a cheap text word (recall). In pruning, a text word that passes the removal test is
   still kept when one of its reader test records would then be found in its concept only through headings, as long as
   its cost is under 5% of the string (--r84-limit). The cost is the stored cost against the narrowed string in the v7
   pass and the fresh cost against the current string in the R8-1 passes; above the limit the word is removed as before.

How the rules are applied where the design left a choice (all logged in step8_v8.json):
- R8-1: the reader test records a string finds are worked out as in v7, from each term's stored test records and one
  PubMed check of the filter and narrowing clauses. Costs within a pass are not re-measured; ties keep block order.
  For a string under 10,000 records each term's record set inside the string is fetched once and costs are set
  arithmetic; the string of every pass that removes a term is checked against a fresh PubMed count, and the pass is
  redone on fresh counts if the two differ. E counts development and validation records, also with --evidence dev.
  R5 and R6 run in the v7 pass only.
- R8-2: a text term is a term with no index tag inside it ([mh], [majr], [pa], [sh], [nm], [pt], [dp], [la]); it must
  find at least one reader test record. The broader term may be any reader term of the concept that PubMed accepted.
  Two wordings that differ only in hyphens, spaces or quotes are one term. An added term is appended to its block
  before narrowing, its cost in the merged string is measured, and the v7 packet rule (R2) can protect it.
  A term that lies by its wording inside a term the merge chose is not added: the string already finds every record
  it finds, and as a second form it could only take the place of the broader form in pruning.
- R8-3: the loss is measured with one PubMed check of the filter on the reader test set, against the development
  records the merged blocks find by their stored test records. The frame's design is read as in v7 (design_filter).
- R8-4: all stored test records of the word count (development and validation), whether or not the string finds
  them. A record counts when no other text word left in the concept finds it and a heading left in the concept does.
  A heading is a term v7 treats as one ([mh], [majr], [pa], [sh]); as in v7, an [nm] term counts as a text word.
- The floor of the v7 pass stays 1% of the stored merged string, also when R8-2 added a term or R8-3 changed the filter.
- --evidence-share S (stress check of R8-1 only): the records R8-1 protects, and E in its floor, are limited to a
  share S of the reader test set, chosen by a hash of each record's PMID. Everything before R8-1 is unchanged.
- The files are written to a hidden folder beside the output folder, which is renamed to its label as the last step.
  A run that failed leaves no folder, an existing folder is never written into, and a folder with the label is complete.

R8-5 (added 22 December 2026, after group 5 was scored; not in the design document). The v7 pruning pass keeps every
   validation record the string finds, as well as every development record. Reason: on a review with four AND-ed
   concept blocks (32544153) the pass kept 63 of 63 development records, lost 3 of the 30 validation records the string
   found (30 of 33 before, 27 of 33 after) and cut the string from 8,697 to 1,044 records; the validation loss was the
   visible sign that pruning had fitted the development records. Development and validation together are the whole
   reader test set, so with r85 the pass loses no reader test record, whatever that record costs, and no reader test
   record is left as a check. The guarantee is on test records, not on terms: another term may be pruned instead.
   With r81 on as well, R8-1 can still drop validation records under --evidence dev or --evidence-share below 1, so
   r85 with r81 and --evidence dev is refused.

What 'val' in the output means: as in v7, R6 uses the validation third of the reader test set. R8-1 (unless
--evidence dev), R8-2 and R8-4 use it too: R8-1 keeps every validation record the string finds after the v7 pass,
R8-2 chooses and protects its term on development and validation records together, and R8-4 keeps a word for either.
R8-5 keeps every validation record in the v7 pass. With any of these four on (so in the frozen version), 'val' is
in-sample and is not a check of the string. Only narrowing, R8-3 and the v7 pruning test without r85 leave the
validation records unused.

Usage: python3 step8_v8.py PMID RUN_LABEL ELEMENTS_LABEL OUT_LABEL [--rules frozen | LIST] [--floor one|ne|2ne]
                           [--r84-limit 0.05] [--evidence devval|dev] [--evidence-share 1.0] [--no-sets]
  --rules           "frozen" (= r82,r83,r84,r85, version 8), or a comma-separated list from r81,r82,r83,r84,r85;
                    default none, which is v7 behaviour. There is no "all".
  --evidence-share  share of the reader test set that R8-1 uses (default 1.0; 0.5 for the stress check)
  --no-sets         R8-1 measures every cost by a fresh PubMed count (same decisions; more calls)
This script has no list of training or held-out reviews: it runs on any PMID it is given. replay_v8.py holds the list.
"""
import argparse, hashlib, json, math, os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R, run_strands as S, merge_v4 as M4

MIN_CUT, MAX_LOSS, MIN_CIT, FLOOR, LONG, MIN_EVID = 0.30, 0.05, 20, 0.01, 6000, 40
HUMANS = " NOT (animals[mh] NOT humans[mh])"
D_OBS = ('("Epidemiologic Studies"[mh] OR "Registries"[mh] OR cohort*[tiab] OR "case control"[tiab] OR "follow up"[tiab] OR '
         '"followed up"[tiab] OR observational[tiab] OR longitudinal[tiab] OR prospective*[tiab] OR retrospective*[tiab] OR '
         '"cross sectional"[tiab] OR registr*[tiab] OR epidemiolog*[tiab])')
HEAD = re.compile(r"\[(mh|majr|pa|sh|mesh)", re.I)
CIT = re.compile(r"(^|[^a-z])(refs?|references?|citing|cited|citations?|similar|related|bibliograph\w*)([^a-z]|$)")
STOP = {"or", "and", "of", "the", "any", "in", "with", "a", "an", "to", "for"}
# v8
RULES = ("r81", "r82", "r83", "r84", "r85")
FROZEN = ("r82", "r83", "r84", "r85")   # version 8
CORE_SHARE, NEST_SHARE, PROT_SHARE, SET_LIMIT = 0.7, 0.9, 0.9, 10000
INDEXED = re.compile(r"\[(mh|majr|pa|sh|mesh|nm|pt|dp|la)", re.I)   # R8-2: a text term has none of these inside it
RCT_COMPLETED = ("(randomized controlled trial[pt] OR controlled clinical trial[pt] OR random*[tiab] OR placebo[tiab] OR "
                 "clinical trials as topic[mesh:noexp] OR trial[tiab]) NOT (animals[mh] NOT humans[mh])")
assert RCT_COMPLETED == S.COCHRANE_RCT.replace("randomized[tiab]", "random*[tiab]").replace(" OR randomly[tiab]", "").replace("trial[ti]", "trial[tiab]")
FIELD_COVERS = {"tw": {"tw", "tiab", "ti"}, "tiab": {"tiab", "ti"}, "ti": {"ti"}}
DEPENDS = ("run_stirl4.py", "run_strands.py", "merge_v4.py", "eutils.py")   # the modules this script decides with; hashed into the manifest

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

class PM(S.PM):
    """S.PM with a count of the PubMed requests made, by phase of the builder (a retried request counts once)."""
    def __init__(self, cap, block): super().__init__(cap, block); self.calls, self.phase = {}, "narrowing"
    def es(self, term, retmax=0):
        self.calls[self.phase] = self.calls.get(self.phase, 0) + 1; return super().es(term, retmax)

# R8-2: nesting by wording
def lex(t):
    """One text word or phrase as (words, truncated, field); None for a composite or indexed term."""
    m = re.fullmatch(r'"?([^"\[\]()]+?)"?\[(tiab|ti|tw)\]', t.strip(), re.I)
    if not m or re.search(r"\b(AND|OR|NOT)\b", m.group(1)): return None
    b = re.sub(r"[\s\-]+", " ", m.group(1).lower()).strip(); w = b.rstrip("*").strip().split()
    return (tuple(w), b.endswith("*"), m.group(2).lower()) if w and not any("*" in x for x in w) else None

def lex_broader(y, x):
    """True when y finds by its wording everything x finds: the same words under a shorter truncation, or x is a
    phrase that contains the word or phrase y (in a field y covers)."""
    if y is None or x is None: return False
    (yw, ystar, yf), (xw, xstar, xf) = y, x
    if xf not in FIELD_COVERS[yf]: return False
    n = len(yw)
    for i in range(len(xw) - n + 1):
        if xw[i:i + n - 1] != yw[:n - 1]: continue
        w, cut = xw[i + n - 1], xstar and i + n == len(xw)   # cut: this word of x is itself truncated
        if (w.startswith(yw[-1]) if ystar else (w == yw[-1] and not cut)): return True
    return False

def text_anchors(frame, m, readers, pm):
    """R8-2: for each concept, the text term with pooled support of at least ceil(0.7 n) readers that finds the most
    reader test records, with the readers who support it and whether it meets the protection bar."""
    ids = [c["id"] for c in frame["concepts"]]; N = len(readers); core = math.ceil(CORE_SHARE * N); out = []
    parsed = [M4.reader_terms(r, frame, lambda s: None, i + 1)[0] for i, r in enumerate(readers)]
    for c in ids:
        who = {}
        for ri, bl in enumerate(parsed):
            for t in bl.get(c, []): who.setdefault(M4.key(t), set()).add(ri)
        rows = [x for x in m["stats"][c]["terms"] if "dropped" not in x]
        H = {x["term"]: set(x.get("dev", [])) | set(x.get("val", [])) for x in rows}
        L = {x["term"]: lex(x["term"]) for x in rows}; W = {x["term"]: who.get(M4.key(x["term"]), set()) for x in rows}
        def pooled(x, target, st):
            t = x["term"]; sup = st["sup"]
            if not st["started"]:
                st["started"] = True; sup |= W[t]
                for y in rows:
                    if y is not x and lex_broader(L[y["term"]], L[t]) and W[y["term"]]:
                        sup |= W[y["term"]]; st["via"].append([y["term"], "wording"])
            while len(sup) < target:
                pool = [y for y in rows if y is not x and y["term"] not in st["tried"] and W[y["term"]] - sup
                        and H[y["term"]] >= H[t] and y["records"] >= NEST_SHARE * x["records"]]
                if len(sup | set().union(*[W[y["term"]] for y in pool])) < target: break   # the target cannot be reached
                y = max(pool, key=lambda y: (len(W[y["term"]] - sup), -y["records"])); st["tried"].add(y["term"])
                n = pm.count(f"({t}) AND ({y['term']})"); st["counts"] += 1
                if n >= NEST_SHARE * x["records"]: sup |= W[y["term"]]; st["via"].append([y["term"], f"finds {n} of its {x['records']} records"])
            return len(sup)
        best, counts = None, 0   # most test records first; among equals a term the merge chose, then fewer records
        for x in sorted([x for x in rows if not INDEXED.search(x["term"]) and H[x["term"]]], key=lambda x: (-len(H[x["term"]]), not x.get("chosen"), x["records"])):
            st = {"sup": set(), "via": [], "tried": set(), "counts": 0, "started": False}; ok = pooled(x, core, st) >= core; counts += st["counts"]
            if ok: best = (x, st); break
        if not best:
            out.append({"concept": c, "term": None, "note": f"no text term with the support of {core} of {N} readers finds a reader test record", "pubmed_counts": counts}); continue
        x, st = best; t = x["term"]
        # a term inside a merge-chosen term by wording is not added: the string already finds all its records
        inside = None if x.get("chosen") else next((y["term"] for y in rows if y.get("chosen") and lex_broader(L[y["term"]], L[t])), None)
        block = set().union(*[H[y["term"]] for y in rows if y.get("chosen")]) | H[t]
        alone = len(H[t]) >= PROT_SHARE * len(block); before = st["counts"]
        unanimous = not inside and alone and pooled(x, N, st) == N; counts += st["counts"] - before
        out.append({"concept": c, "term": t, "votes": x["votes"], "support": len(st["sup"]), "readers": N, "needed": core,
                    "pooled_from": st["via"], "test_records": len(H[t]), "block_test_records": len(block), "records": x["records"],
                    "chosen_by_merge": bool(x.get("chosen")), "added": not x.get("chosen") and not inside, "inside_chosen_term": inside,
                    "meets_protection_bar": bool(unanimous),
                    "pubmed_counts": counts})
    return out

def stored_cap(pmid, run, el_label):
    """The PubMed date cap the stored counts were measured under: 'pubmed_cap' in the manifest of the elements run and
    of the strand run. The review's extraction files (which R.cap_date reads) are not opened."""
    caps = {}
    for l in (el_label, run):
        f = f"{R.EV}/runs/{pmid}/{l}/manifest.json"
        c = json.load(open(f)).get("pubmed_cap") if os.path.exists(f) else None
        if c: caps[l] = c
    if not caps: sys.exit(f"no pubmed_cap in the manifest of runs/{pmid}/{el_label} or runs/{pmid}/{run}; the builder does not read the cap from anywhere else")
    if len(set(caps.values())) > 1: sys.exit(f"the elements run and the strand run were capped at different dates ({caps}); the stored counts are not comparable")
    cap = next(iter(caps.values()))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cap): sys.exit(f"pubmed_cap {cap!r} is not a date")
    return cap, caps

def main():
    ap = argparse.ArgumentParser(description="Step 8 builder v8: v7 plus rules R8-1 to R8-5, each behind a switch; version 8 is --rules frozen.")
    ap.add_argument("pmid"); ap.add_argument("run"); ap.add_argument("elements"); ap.add_argument("out")
    ap.add_argument("--rules", default=""); ap.add_argument("--floor", default="ne", choices=["one", "ne", "2ne"])
    ap.add_argument("--r84-limit", type=float, default=0.05); ap.add_argument("--evidence", default="devval", choices=["devval", "dev"])
    ap.add_argument("--evidence-share", type=float, default=1.0); ap.add_argument("--no-sets", action="store_true")
    a = ap.parse_args(); pmid, run, el_label, label = a.pmid, a.run, a.elements, a.out
    if not 0 < a.evidence_share <= 1: sys.exit("--evidence-share must be above 0 and at most 1")
    rules = sorted({r.strip().lower() for r in a.rules.split(",") if r.strip()})
    rules = list(FROZEN) if rules == ["frozen"] else [] if rules == ["none"] else rules
    if [r for r in rules if r not in RULES]: sys.exit(f"unknown --rules {a.rules!r}: use frozen or none alone, or a list from {', '.join(RULES)}")
    r81, r82, r83, r84, r85 = (r in rules for r in RULES)
    if r81 and r85 and a.evidence == "dev": sys.exit("r85 with r81 and --evidence dev is refused: R8-1 would drop the validation records R8-5 keeps")
    d = f"{R.EV}/runs/{pmid}/{run}"; root = f"{R.EV}/runs/{pmid}/{label}"
    if os.path.exists(root): sys.exit(f"{root} already exists; an existing folder is not overwritten")
    J = lambda f: json.load(open(f"{d}/{f}"))
    frame, m, mg = J("frame.json"), J("merge_v4_diag.json"), J("marginal_v4.json"); ids = [c["id"] for c in frame["concepts"]]
    readers = J("readers.json"); cit = citation_records(readers)
    els = json.load(open(f"{R.EV}/runs/{pmid}/{el_label}/optional.json"))["elements"]
    cap, caps = stored_cap(pmid, run, el_label)
    pm = PM(cap.replace("-", "/"), {pmid}); log = lambda s: print(f"[{R.now()}] {pmid} {s}", flush=True)
    log(f"step 8 builder v8, rules {rules or 'none (v7)'}, floor {a.floor}, R8-4 limit {a.r84_limit}, evidence {a.evidence}"
        + (f" (share {a.evidence_share})" if a.evidence_share < 1 else "") + f", PubMed cap {cap}")
    design = f" AND {S.COCHRANE_RCT}" if m.get("design_filter") else ""
    chosen = {c: [x["term"] for x in m["stats"][c]["terms"] if x.get("chosen")] for c in ids}
    hitsof = {c: {x["term"]: set(x.get("dev", [])) | set(x.get("val", [])) for x in m["stats"][c]["terms"]} for c in ids}
    string = lambda cur, sfx: " AND ".join("(" + " OR ".join(f"({t})" for t in cur[c]) + ")" for c in ids) + design + sfx
    T = m["pooled_test_set"]; dev, val = set(m["development"]), set(m["validation"])
    # R8-2: a text anchor for each concept, added to its block when the merge did not choose it
    anchors8, added = [], {}
    if r82:
        pm.phase = "R8-2 anchors"; anchors8 = text_anchors(frame, m, readers, pm)
        for x in anchors8:
            if x["term"] and x["added"]: chosen[x["concept"]].append(x["term"]); added.setdefault(x["concept"], set()).add(x["term"])
            log(f"R8-2 {x['concept']}: " + (f"{x['term']} ({x['support']} of {x['readers']} readers, {x['test_records']}/{x['block_test_records']} test records, "
                f"{x['records']} records) {'ADDED' if x['added'] else 'already chosen' if x['chosen_by_merge'] else 'not added: inside the chosen term ' + x['inside_chosen_term']}"
                f"{', meets the protection bar' if x['meets_protection_bar'] else ''}" if x["term"] else x["note"]))
    # R8-3: the fixed trial filter is tested; replaced once by the completed form when it loses too much
    r83_log = None
    if r83 and design:
        pm.phase = "R8-3 filter"; cd = set(dev)
        for c in ids: cd &= set().union(*[hitsof[c][t] for t in chosen[c]])
        lost = cd - pm.hits(S.COCHRANE_RCT, T); swap = len(lost) > MAX_LOSS * len(cd)
        r83_log = {"dev_found_by_concept_blocks": len(cd), "dev_lost_by_fixed_filter": len(lost), "loss": round(len(lost) / len(cd), 3) if cd else 0,
                   "limit": MAX_LOSS, "form_used": "completed" if swap else "fixed", "filter": RCT_COMPLETED if swap else S.COCHRANE_RCT, "design_elements_not_tested": []}
        if swap: design = f" AND {RCT_COMPLETED}"
        log(f"R8-3: the trial filter loses {len(lost)}/{len(cd)} development records the concept blocks find -> {r83_log['form_used']} form")
    elif r83: r83_log = {"note": "the frame sets no trial design; the rule does not apply"}
    # R1 and R4: narrowing
    pm.phase = "narrowing"
    n0 = pm.count(string(chosen, "")); d0 = pm.hits(string(chosen, ""), T) & dev; c0 = d0 & cit
    if r83 and design: r83_log["dev_lost_by_form_used"] = len(cd - d0)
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
        if r83 and design and e.get("kind") == "design":   # R8-3: the trial filter is the one design restriction
            decisions.append({"id": e["id"], "kind": "design", "added": False, "note": "not tested: the trial filter is on (R8-3)"})
            r83_log["design_elements_not_tested"].append(e["id"]); log(f"R8-3: design element {e['id']} not tested"); continue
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
        ch = [x for x in m["stats"][c["id"]]["terms"] if x.get("chosen") or x["term"] in added.get(c["id"], ())]
        for alt in [a_ for a_ in re.split(r"\s+or\s+|/", c["name"]) if stems(a_)]:
            z = [(round(len(stems(heading(x["term"])) & stems(alt)) / len(stems(heading(x["term"])) | stems(alt)), 3), x["votes"], -x["records"], x["term"])
                 for x in ch if heading(x["term"])]
            z = [y for y in z if y[0] > 0]
            if z: prot.add(max(z)[3]); anchors.setdefault(c["id"], []).append([alt, max(z)[3], max(z)[0]])
            else: anchors.setdefault(c["id"], []).append([alt, None, 0])
        prot |= {x["term"] for x in ch if in_packet(x["term"], txt, words)}
    for x in anchors8:   # R8-2: protection of the text anchor (all readers, 90% of the block's test records)
        if not x["term"]: continue
        x["protected_by"] = "R2 (packet word)" if x["term"] in prot else "R8-2" if x["meets_protection_bar"] else None
        if x["meets_protection_bar"]: prot.add(x["term"])
    # R5: one form per term, with the survivor's true marginal cost in the merged string
    pm.phase = "R5 forms"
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
    pm.phase = "R8-2 anchors"
    for x in anchors8:   # R8-2: an added term has no stored cost; measure it in the merged string
        c, t = x["concept"], x["term"]
        if not t: continue
        if x["added"] and t not in merged[c]: x["merged_with"] = next(p[1] for p in pairs if p[0] == c and t in p[2])
        elif x["added"] and (c, t) not in cost and len(merged[c]) > 1:
            tr = dict(merged); tr[c] = [y for y in merged[c] if y != t]; cost[(c, t)] = max(0, n0 - pm.count(string(tr, "")))
        x["cost_in_merged_string"] = cost.get((c, t))
    seen = set(base)
    for c in ids:
        for t in merged[c]:
            cost.setdefault((c, t), 0)
            if (c, t) not in seen: base.append((c, t)); seen.add((c, t))
    order = sorted([z for z in base if z[1] in merged[z[0]]], key=lambda z: -cost[z])   # stable: ties keep the stored order
    log(f"R5: {len(pairs)} duplicate forms merged")
    # R2 + R3 + R6: pruning on stored per-term hits (OR and AND of blocks are set operations on the test records)
    pm.phase = "v7 pruning pass"
    S_ = pm.hits(f"all[sb]{design}{sfx}", T) if (design or sfx) else set(T)
    def ev(cur):
        s = set(S_)
        for c in ids: s &= set().union(*[hitsof[c][t] for t in cur[c]])
        return s
    def only_headings(c, t, tr):
        """R8-4: the reader test records of text word t that, without t, only headings would find in concept c."""
        U = lambda ts: set().union(*[hitsof[c][y] for y in ts])
        return (hitsof[c][t] - U([y for y in tr[c] if not HEAD.search(y)])) & U([y for y in tr[c] if HEAD.search(y)])
    events = []   # every removal and every R8-4 keep, in order
    floor = FLOOR * mg["total"]; cur = {c: list(v) for c, v in merged.items()}
    evid = ev(cur); r6 = len(evid) >= MIN_EVID; noev = []; held = 0
    if r6:   # R6: no free ride for a floor-exempt word that found no reader test record
        for c in ids:
            for t in list(cur[c]):
                if t in prot or HEAD.search(t) or cost[(c, t)] >= floor or len(cur[c]) == 1: continue
                if not hitsof[c][t]: cur[c].remove(t); noev.append([c, t])
    keep = ev(cur) & ((dev | val) if r85 else dev)   # R8-5: the v7 pass also keeps the validation records
    for c, t in order:
        if t not in cur[c] or len(cur[c]) == 1 or t in prot: continue
        if not HEAD.search(t) and cost[(c, t)] < floor: held += 1; continue
        tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]
        if keep <= ev(tr):
            if r84 and not HEAD.search(t) and cost[(c, t)] < a.r84_limit * nq:   # R8-4: heading cover does not remove a cheap text word
                oh = only_headings(c, t, tr)
                if oh: events.append(["kept by R8-4", "v7 pass", c, t, cost[(c, t)], round(a.r84_limit * nq, 1), sorted(oh)]); continue
            cur = tr; events.append(["removed", "v7 pass", c, t, cost[(c, t)]])
    # R8-1: pruning on fresh costs, repeated until a pass removes nothing
    passes, sets, keep1 = [], None, None
    def Q(cu):   # the records of a string, from the record sets of its terms inside the string
        s = None
        for c in ids:
            u = set().union(*[v for k, v in sets[c].items() if k == "" or k in cu[c]]); s = u if s is None else s & u
        return s
    if r81:
        pm.phase = "R8-1 passes"
        sub = set(T) if a.evidence_share >= 1 else {t for t in T if int(hashlib.sha256(("r81:" + t).encode()).hexdigest(), 16) % 10000 < a.evidence_share * 10000}
        G = ((dev | val) if a.evidence == "devval" else dev) & sub; keep1 = ev(cur) & G
        def fetch(cu):   # one request per unprotected term, one per concept for the terms that cannot be removed
            out = {}
            for c in ids:
                fixed = [t for t in cu[c] if t in prot] if len(cu[c]) > 1 else list(cu[c]); out[c] = {}
                for k, g in ([("", fixed)] if fixed else []) + [(t, [t]) for t in cu[c] if t not in fixed]:
                    tr = dict(cu); tr[c] = g; r = pm.es(string(tr, sfx), SET_LIMIT); got = set(r.get("idlist", []))
                    if int(r["count"]) != len(got): return None
                    out[c][k] = got
            return out
        setsok = not a.no_sets
        while True:
            start = {c: list(v) for c, v in cur.items()}; N = pm.count(string(cur, sfx)) if sets is None else len(Q(cur))
            if passes and passes[-1]["records_after"] is None: passes[-1]["records_after"] = N
            if sets is None and setsok and N < SET_LIMIT:
                sets = fetch(cur)
                if sets is not None and len(Q(cur)) != N: sets = None
                if sets is None: setsok = False; log("R8-1: the record sets do not add up to the count of the string; costs are measured by fresh counts")
            mode = "record sets" if sets is not None else "fresh counts"; k = len(passes) + 1
            E = max(1, len(ev(cur) & sub)); fl = {"one": FLOOR * N, "ne": max(FLOOR * N, N / E), "2ne": max(FLOOR * N, 2 * N / E)}[a.floor]
            costs = []
            for c in ids:
                for t in cur[c]:
                    if t in prot or len(cur[c]) == 1: continue
                    tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]
                    costs.append((N - (len(Q(tr)) if sets is not None else pm.count(string(tr, sfx))), c, t))
            tested = sorted([z for z in costs if HEAD.search(z[2]) or z[0] >= fl], key=lambda z: -z[0])   # costliest first; ties keep block order
            acts, held1 = [], []
            for u, c, t in tested:
                if len(cur[c]) == 1: held1.append([c, t, u, "kept: the last term of its block"]); continue
                tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]
                if not keep1 <= ev(tr): held1.append([c, t, u, "kept: a reader test record would be lost"]); continue
                if r84 and not HEAD.search(t) and u < a.r84_limit * N:
                    oh = only_headings(c, t, tr)
                    if oh: acts.append(["kept by R8-4", f"R8-1 pass {k}", c, t, u, round(a.r84_limit * N, 1), sorted(oh)]); continue
                cur = tr; acts.append(["removed", f"R8-1 pass {k}", c, t, u])
            removed = [z for z in acts if z[0] == "removed"]
            if sets is not None and removed and pm.count(string(cur, sfx)) != len(Q(cur)):   # the sets must give what fresh counts give
                log("R8-1: set arithmetic and a fresh count disagree; the pass is redone on fresh counts"); cur, sets, setsok = start, None, False; continue
            events += acts
            passes.append({"pass": k, "costs_from": mode, "records": N, "test_records_found": len(ev(start) & sub), "floor_records": round(fl, 1),
                           "terms_measured": len(costs), "terms_tested": len(tested), "removed": [z[2:5] for z in removed],
                           "kept_by_R8-4": [z[2:5] for z in acts if z[0] != "removed"], "tested_and_kept": held1, "records_after": len(Q(cur)) if sets is not None else (None if removed else N)})
            log(f"R8-1 pass {k} ({mode}): {N} records, floor {fl:.1f}, {len(tested)} of {len(costs)} terms tested, {len(removed)} removed"
                + (": " + ", ".join(f"{z[3]} ({z[4]})" for z in removed) if removed else ""))
            if not removed: break
    pm.phase = "final string"
    q = string(cur, sfx); n = pm.count(q); h = pm.hits(q, T)
    for x in anchors8:   # R8-2: what the anchor adds to the final string
        c, t = x["concept"], x["term"]
        if not t: continue
        x["in_final_string"] = t in cur[c]; x["protected"] = t in prot
        if (x["added"] or x["protected"]) and t in cur[c] and len(cur[c]) > 1:
            tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]; x["cost_in_final_string"] = n - pm.count(string(tr, sfx))   # a fresh count: a protected term has no record set of its own
    kept84 = []   # R8-4: each word kept, and the headings pruned after it that find the records it was kept for
    for i, e in enumerate(events):
        if e[0] != "kept by R8-4" or any(w["concept"] == e[2] and w["term"] == e[3] for w in kept84): continue
        same = [z for z in events[i:] if z[0] == e[0] and z[2:4] == e[2:4]]; rec = set().union(*[set(z[6]) for z in same])
        kept84.append({"concept": e[2], "term": e[3], "kept_in": [z[1] for z in same], "cost": e[4], "limit_records": e[5], "test_records_only_headings_find": sorted(rec),
                      "headings_pruned_in_its_place": [[z[3], z[4], z[1]] for z in events[i:] if z[0] == "removed" and z[2] == e[2] and HEAD.search(z[3]) and hitsof[e[2]][z[3]] & rec],
                      "in_final_string": e[3] in cur[e[2]]})
    for w in kept84: log(f"R8-4 kept {w['concept']} {w['term']} (cost {w['cost']}, limit {w['limit_records']}); headings pruned in its place: {[z[0] for z in w['headings_pruned_in_its_place']] or 'none'}")
    v8 = {"rules": rules, "floor_option": a.floor, "r84_limit": a.r84_limit, "evidence": a.evidence, "evidence_share": a.evidence_share,
          "sets_allowed": not a.no_sets, "pubmed_cap": cap, "r81_test_records_protected": len(keep1) if r81 else None,
          "r82_text_anchors": anchors8 if r82 else None, "r83_trial_filter": r83_log, "r84_words_kept": kept84 if r84 else None,
          "v7_pass_removed": [e[2:5] for e in events if e[0] == "removed" and e[1] == "v7 pass"],
          "v7_pass_test_records_protected": {"dev": len(keep & dev), "val": len(keep & val)},
          "records_after_v7_pass": passes[0]["records"] if passes else n,
          "r81_passes": passes if r81 else None, "r81_removed": sum(len(p["removed"]) for p in passes) if r81 else None,
          "pubmed_calls": dict(pm.calls), "pubmed_calls_total": sum(pm.calls.values())}
    res = {"merged_records": n0, "narrowed_records": nq, "records": n, "dev": f"{len(h & dev)}/{len(dev)}", "val": f"{len(h & val)}/{len(val)}",
           "floor": FLOOR, "held_by_floor": held, "duplicate_forms_merged": len(pairs), "test_records_found_by_narrowed_string": len(evid),
           "evidence_floor_on": r6, "dropped_no_evidence": len(noev), "terms": {c: len(cur[c]) for c in ids}, "length": len(q), "too_long": len(q) > LONG,
           "decisions": decisions, "anchors": anchors, "protected": sorted(prot), "saturation": m.get("saturation"), "string": q,
           "merged_forms": pairs, "words_dropped_no_evidence": noev, "test_order": [[c, t, cost[(c, t)]] for c, t in order], "v8": v8}
    here = os.path.dirname(os.path.abspath(__file__))
    inputs = {f"{run}/{x}": f"{d}/{x}" for x in ("frame.json", "readers.json", "merge_v4_diag.json", "marginal_v4.json")}
    inputs.update({f"{el_label}/optional.json": f"{R.EV}/runs/{pmid}/{el_label}/optional.json", "input_packet.json": f"{R.EV}/data/extraction/{pmid}/input_packet.json"})
    meta = {"pmid": pmid, "mode": "step 8 builder v8", "label": label, "strands": run, "elements": el_label, "ended": R.now(),
            "script_sha256": R.sha(os.path.abspath(__file__)), "rules": rules, "floor": a.floor, "r84_limit": a.r84_limit,
            "evidence": a.evidence, "evidence_share": a.evidence_share, "sets_allowed": not a.no_sets, "pubmed_cap": cap, "pubmed_cap_from": caps,
            "depends_sha256": {x: R.sha(f"{here}/{x}") for x in DEPENDS},
            "inputs_sha256": {k: R.sha(v) for k, v in inputs.items()},
            "pubmed_calls": sum(pm.calls.values()), "pubmed_calls_by_phase": dict(pm.calls)}
    # written to a hidden folder beside the output folder (score_run.py does not see it) and renamed as the last step:
    # a run that failed leaves no folder, an existing folder is never written into, and a folder with the label is complete
    stage = f"{R.EV}/runs/{pmid}/.{label}.staging-{os.getpid()}"
    try:
        os.makedirs(stage)
        with open(f"{stage}/step8_v8.json", "w") as fh: json.dump(res, fh, indent=1)
        with open(f"{stage}/final_plan.txt", "w") as fh: fh.write("STIR-L4 Step 8 builder v8\n```\n" + q + "\n```\n")
        R.manifest(stage, meta)
        for i in range(6):   # OneDrive can hold the name of a folder deleted a moment ago: wait for it, up to 25 seconds
            err = RuntimeError(f"{root} appeared during the run; nothing was written into it")
            if not os.path.exists(root):
                try: os.rename(stage, root); break
                except OSError as e: err = e
            if i == 5: raise err
            time.sleep(5)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True); raise
    log(f"{label}: {n0} -> {nq} -> {n} records, dev {res['dev']}, val {res['val']}, {len(q)} characters; pairs {len(pairs)}, no-evidence words dropped {len(noev)} (R6 {'on' if r6 else 'off'}); "
        f"rules {rules or 'none'}; {sum(pm.calls.values())} PubMed calls")

if __name__ == "__main__":
    main()
