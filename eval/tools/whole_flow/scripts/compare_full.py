"""Coverage of the three strings of a whole-flow run, per review and pooled (specification section 3).

  A  the packet-fed builder, as for reviews 1 to 25      runs/<pmid>/<arm_a_label of builder_config.json>
  B  the builder fed by the hand-over, as built          runs/<pmid>/<LABEL>_built
  C  the string certified in the dialogue                runs/<pmid>/<LABEL>

Usage: python3 compare_full.py PMID [PMID ...] --label LABEL [--builder-config builder_config.json] [--no-rescore]
                               [--dry-run [--dry-root DIR]]

Scoring is score_run.py's, used by import and unchanged: score_run.score(pmid) is run for each review (it scores every
arm folder of the review and rewrites runs/<pmid>/scores.json; --no-rescore reads the file as it is). The measures
and the pass rule are those of group_gate.py: relative recall against the reports the review's own search finds,
pooled at least 90% and no review below 80%, applied to string C.

What counts:
- String C counts only for a run that run_full.run_state() calls finished: a manifest with failed false, an end time
  and one of the two stop texts of run_full.run_state, whose final_plan.txt and transcript.jsonl (and protocol.md, for a run to the protocol) are the files the manifest lists (run_panel.py
  uses the same test). A failed, unfinished or changed run is a failed review: 0 found, and the gate fails. That
  includes a run in which the assistant went on to Step 9 without a CERTIFY line (certified_without_line).
- An arm counts as scored only when its final_plan.txt exists now and the string in scores.json is the string of that
  file. score_run.py keeps the entries of arms whose folder was moved away; such an entry is not used.
- String B counts only when its manifest names the hand-over of this run.

Written: runs/<pmid>/compare.json (one entry per LABEL). The PMIDs of lost and gained reports are written there and
nowhere else: the printed table holds counts only, and compare.json enters no kit file and no agent's input.
Scoring and the update of compare.json are done under a lock file per review (runs/<pmid>/.compare_full.lock), which
keeps two compare_full.py processes apart; it does not stop another script from scoring at the same time, so after the
first scoring of a batch use --no-rescore.

A review is opened only if it is listed in docs/run_release.json (checked first). Reviews released for the wiring check
are not pooled with others, and their table is marked as no result.

When the repeat build of string A exists (arm_a_repeat_label, made by run_full.py --packet-arm), the run-to-run
spread of A is reported, and an A to B difference inside that spread is reported as not distinguishable. A string A made
by the pipeline script itself was built with the project's working folder and memory index in the agents' view;
strings B and C, and any build by --packet-arm, were not. The table says so, and the repeat of A under clean
surroundings is then the closer comparison for B.

When the builder configuration switches on the limit on records that PubMed labels "Review" (builder v9), every scored
string that holds this limit is scored once more without it, with the two queries of score_run.py. For A, its repeat and
B that is the string version 8 with the fix builds from the same strand runs. In C the limit is looked for wherever it
stands at the top level of the string, and the table says what the conversation did with it. Then criterion H2 of
ACCEPTANCE_CRITERIA_v9.txt is printed for B and for C: at most one reference report lost through the limit in any review,
and at most 1% of the reference reports pooled, over the reviews in the gate. It changes neither the recall gate nor the
exit code. A run is compared only under the configuration of its own builder version (for version 8:
--builder-config builder_config_v8.json).
"""
import argparse, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_full as F
R = F.R


NOT_CLEAN = "as the pipeline script runs: the project's working folder and memory index were in the agents' view"

def is_design(v): return bool(v) and str(v).strip().lower() not in ("null", "none", "no", "not restricted", "not specified", "false")

def frame_of(arm_dir, runs, cfg):
    """The frame and the narrowing decisions behind a builder arm (arm folder made by the pipeline or by run_full.py)."""
    out = {"concepts": None, "design": None, "narrowing_added": None}
    if not os.path.isdir(arm_dir): return out
    mf = f"{arm_dir}/manifest.json"; man = json.load(open(mf)) if os.path.exists(mf) else {}
    pmid = os.path.basename(runs)
    cands = [f"{runs}/{man['strands']}/frame.json"] if man.get("strands") else []
    for root in (arm_dir, arm_dir[:-len("_built")] if arm_dir.endswith("_built") else arm_dir):
        cands.append(f"{root}/builder_root/runs/{pmid}/{cfg['labels']['strands']}/frame.json")
    f = next((c for c in cands if os.path.exists(c)), None)
    if f:
        fr = json.load(open(f)) or {}; out["concepts"] = [c.get("name") for c in fr.get("concepts", [])]
        out["design"] = fr.get("design") if is_design(fr.get("design")) else None
    for name in dict.fromkeys([cfg["step8_result"], "step8_v7.json", "step8_v8.json", "step8_v9.json", "step8_v10.json"]):
        if os.path.exists(f"{arm_dir}/{name}"):
            out["narrowing_added"] = sorted(f"{d.get('id')}:{d.get('kind')}" for d in json.load(open(f"{arm_dir}/{name}")).get("decisions", []) if d.get("added"))
            break
    return out


class review_lock:
    """One compare_full.py process per review at a time (scoring rewrites scores.json; compare.json is read, changed, written)."""
    def __init__(self, runs, wait=900): self.p, self.wait = f"{runs}/.compare_full.lock", wait
    def __enter__(self):
        t0 = time.time()
        while True:
            try:
                fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd); return self
            except FileExistsError:
                try: pid = int(open(self.p).read().strip() or 0)
                except (OSError, ValueError): pid = 0
                alive = False
                if pid:
                    try: os.kill(pid, 0); alive = True
                    except ProcessLookupError: alive = False
                    except PermissionError: alive = True
                if not alive:
                    try: os.remove(self.p)                              # the lock of a process that no longer runs
                    except OSError: pass
                    continue
                if time.time() - t0 > self.wait: sys.exit(f"{self.p}: held by process {pid} for more than {self.wait} s; another compare_full.py is scoring this review")
                time.sleep(2)
    def __exit__(self, *a):
        try: os.remove(self.p)
        except OSError: pass


def arm_entry(runs, name, arms, last_block):
    """(entry of scores.json, None) when the arm's final_plan.txt exists now and the scored string is its string; else (None, why)."""
    v = arms.get(name); fp = f"{runs}/{name}/final_plan.txt"
    if not os.path.exists(fp):
        return None, f"no final_plan.txt in runs/<pmid>/{name}" + ("; scores.json still holds a score under this name, from a folder that is gone, and it is not used" if v else "")
    if not v: return None, "not scored yet (run without --no-rescore)"
    if "missed" not in v: return None, v.get("error", "not scored")
    q = last_block(open(fp).read())
    if not q or " ".join(q.split()) != v.get("string"):
        return None, "scores.json holds the score of another string than this arm's final_plan.txt (run without --no-rescore)"
    return v, None


def limit_effect(SR, runs, names, arms, rows, found, cap, inc, ref, rescore):
    """Into the row of every scored string: its limit on records that PubMed labels "Review", and the figures with it and
    without it, scored as score_run.py scores a string. With --no-rescore the figures of an earlier comparison are used."""
    cf = f"{runs}/compare.json"; old = json.load(open(cf))["by_label"].values() if os.path.exists(cf) else []
    known = {(w["string"], w["cap"], w["asked_for"]): w for l in old for r in l["arms"].values() for w in [(r.get("review_limit") or {}).get("without_it") or {}] if "string" in w}
    asked = F.sha_text(" ".join(inc))                                    # the list of included reports the figures belong to
    for k, r in rows.items():
        if not r["scored"]: continue
        v = arms[names[k]]; bare, forms = F.split_review_limit(v["string"]); got = set(inc) - set(v["missed"])
        x = r["review_limit"] = {"in_string": forms, "with_it": {"records": v["n_retrieved"], "reference": len(found[k]), "included": len(got)}}
        if k == "C": x["conversation"] = F.review_limit_change(arms[names["B"]]["string"], v["string"]) if rows["B"]["scored"] else "not known, because string B does not count"
        if F.review_label_in(bare): x["must_be_read"] = True; continue       # the label stands in a form the script does not know: no figure
        if not forms: x.update(without_it=x["with_it"], reference_lost=[], included_lost=[]); continue
        w = known.get((bare, cap, asked))
        if rescore:
            n, hit = SR.esearch(bare, cap)["count"], SR.esearch(f"({bare}) AND ({' OR '.join(p + '[uid]' for p in inc)})", cap, retmax=len(inc))
            w = {"string": bare, "cap": cap, "asked_for": asked, "found": sorted(hit["idlist"]), "records": int(n)}
        if w:
            g = set(w["found"]); w = {**w, "reference": len(g & ref), "included": len(g)}
            x.update(without_it=w, reference_lost=sorted(g & ref - got), included_lost=sorted(g - got))


def settings(arm_dir, cfg):
    """The rules and switches a string was built with, from the builder's own result; None when the result is not there."""
    f = f"{arm_dir}/{cfg['step8_result']}"
    if not os.path.exists(f): return None
    d = json.load(open(f)); v8, v9 = d.get("v8") or {}, d.get("v9") or {}; near, sure = v9.get("r92_near_terms_kept") or {}, v9.get("r93_limits") or {}
    return {"rules": v8.get("rules"), "fix_errors": v9.get("fix_errors"), "no_reviews": v9.get("no_reviews"), "near": near.get("share"), "near_limit": near.get("limit"), "limit_sure": sure.get("largest_loss"),
            "spelling": (d.get("v10") or {}).get("spelling"), "covered": (d.get("v10") or {}).get("covered"),
            "protect_share": (d.get("v11") or {}).get("protect_share"),   # the rule on protected terms (step8_v11.py); None when the string was built without it
            "cit_all": bool((d.get("v11") or {}).get("cit_all")), "shared": isinstance(d.get("v11_shared"), dict)}   # the two rules of eval-c19


def one_review(pmid, label, cfg, ev, rescore):
    import score_run as SR                                             # the scorer, unchanged
    runs = f"{ev}/runs/{pmid}"
    made = ((F.run_state(f"{runs}/{label}")["manifest"] or {}).get("builder") or {}).get("step8_result")   # the result file names the builder version
    if made and made != cfg["step8_result"]: sys.exit(f"run {label} of {pmid} was made by another builder version ({made}, not {cfg['step8_result']}); give the configuration of that version with --builder-config")
    if rescore: SR.EV = ev; SR.score(pmid)
    sf = f"{runs}/scores.json"
    if not os.path.exists(sf): sys.exit(f"{sf} is missing; run without --no-rescore")
    s = json.load(open(sf)); arms = s["arms"]
    inc = sorted({r["pmid"] for r in json.load(open(f"{ev}/data/extraction/{pmid}/pubmed_matches.json"))["reports"] if r.get("pmid")})
    exe = arms.get("executed"); relative = bool(exe and "missed" in exe and exe.get("label") != "not reproducible")
    ref = set(inc) - set(exe["missed"]) if relative else set(inc)
    exf = f"{runs}/executed_pubmed.json"; size_outside = bool(json.load(open(exf)).get("size_outside_target")) if os.path.exists(exf) else False
    names = {"A": cfg["arm_a_label"], "B": f"{label}_built", "C": label}
    if cfg.get("arm_a_repeat_label") and os.path.exists(f"{runs}/{cfg['arm_a_repeat_label']}/final_plan.txt"): names["A2"] = cfg["arm_a_repeat_label"]
    st = F.run_state(f"{runs}/{label}"); man = st["manifest"]
    run = {"finished": st["finished"], "state": st["why"], "failed": man.get("failed") if man else None, "failure_state": man.get("failure_state") if man else None,
           "stopped": man.get("stopped") if man else st["why"], "flags": (man.get("flags") or []) if man else [],
           "certified_by": man.get("certified_by") if man else None, "string_check_same": ((man.get("string_check") or {}).get("same") if man else None)}
    found, rows = {}, {}
    for k, name in names.items():
        v, why = arm_entry(runs, name, arms, SR.last_block)
        if v and k == "C" and not st["finished"]: v, why = None, f"the run does not count: {st['why']}"
        if v and k == "B":
            bm = f"{runs}/{name}/manifest.json"; b = json.load(open(bm)) if os.path.exists(bm) else {}
            if not man or b.get("handover_sha256") != man.get("handover_sha256") or b.get("source_run") != label:
                v, why = None, "string B in this folder was not built from the hand-over of this run"
        if v and k in ("A", "A2"):                                    # a build by run_full.py --packet-arm that failed does not count
            am = f"{runs}/{name}/manifest.json"; a_man = json.load(open(am)) if os.path.exists(am) else {}
            if a_man.get("failed"): v, why = None, f"the build of this arm failed ({a_man.get('failure_state')})"
            elif a_man.get("surroundings") and not (a_man.get("ended") and a_man.get("stopped") == "built"): v, why = None, "the build of this arm did not finish"
        if v and k in ("A", "A2"):                                    # strings A and B must come from the same rules
            sa, sb = settings(f"{runs}/{name}", cfg), settings(f"{runs}/{names['B']}", cfg)
            if sa and sb and sa != sb: v, why = None, "this string was built with other settings than string B: " + ", ".join(f"{x} {sa[x]} against {sb[x]}" for x in sa if sa[x] != sb[x])
        if not v: rows[k] = {"arm": name, "scored": False, "why": why}; continue
        found[k] = ref - set(v["missed"])
        rows[k] = {"arm": name, "scored": True, "found_n": len(found[k]), "reference_n": len(ref),
                   "recall": round(len(found[k]) / len(ref), 3) if ref else None, "records": v["n_retrieved"],
                   "size_ratio": v.get("size_ratio"), "records_per_found": round(v["n_retrieved"] / len(found[k]), 1) if found[k] else None,
                   "pubmed_errors": v.get("pubmed_errors")}
        rows[k]["final_plan_sha256"] = R.sha(f"{runs}/{name}/final_plan.txt")
        if k in ("A", "A2"): rows[k]["surroundings"] = a_man.get("surroundings") or NOT_CLEAN
    if F.documents_file(cfg): limit_effect(SR, runs, names, arms, rows, found, s["cap"], inc, ref, rescore)
    def diff(x, y): return {"lost": sorted(found[x] - found[y]), "gained": sorted(found[y] - found[x])} if x in found and y in found else None
    fa, fb = frame_of(f"{runs}/{names['A']}", runs, cfg), frame_of(f"{runs}/{names['B']}", runs, cfg)
    spread = None
    if "A" in found and "A2" in found:
        spread = {"found_A": len(found["A"]), "found_A_repeat": len(found["A2"]), "reports": abs(len(found["A"]) - len(found["A2"])),
                  "differ": sorted(found["A"] ^ found["A2"]), "records_A": rows["A"]["records"], "records_A_repeat": rows["A2"]["records"]}
    ab = diff("A", "B"); both = bool(fa["concepts"] and fb["concepts"])
    out = {"label": label, "scored_utc": R.now(), "basis": "relative recall: reference = included reports the review's own search finds" if relative
           else "absolute recall, reported only: the review's own search is not reproducible (outside the gate)",
           "in_gate": relative, "reference_n": len(ref), "n_included_indexed": len(inc), "size_benchmark": s.get("size_benchmark"), "size_outside_target": size_outside,
           "release": F.load_release()[pmid], "arms": rows, "run": run, "review_failed": "C" not in found,
           "steps_1_to_7": ab, "step_8_conversation": diff("B", "C"), "whole_flow": diff("A", "C"),
           "spread_of_A": spread,
           "A_to_B": (None if not ab else
                      {"difference_reports": len(found["B"]) - len(found["A"]),
                       "verdict": ("not measured: string A was built once" if not spread else
                                   "not distinguishable from the run-to-run spread of A" if abs(len(found["B"]) - len(found["A"])) <= spread["reports"]
                                   else "larger than the run-to-run spread of A")}),
           "A_repeat_to_B": diff("A2", "B"),
           "frames": {"A": fa, "B": fb, "n_concepts_A": len(fa["concepts"]) if fa["concepts"] else None, "n_concepts_B": len(fb["concepts"]) if fb["concepts"] else None,
                      "same_concept_names": fa["concepts"] == fb["concepts"] if both else None,
                      "same_design": fa["design"] == fb["design"] if both else None,
                      "same_narrowing": fa["narrowing_added"] == fb["narrowing_added"] if fa["narrowing_added"] is not None and fb["narrowing_added"] is not None else None,
                      "note": "Descriptive only: concept names are free text of the framing agent, so different names do not by themselves show a different frame."},
           "note": "The PMIDs of lost and gained reports are kept in this file only. It is not copied to the kit and is given to no agent."}
    cf = f"{runs}/compare.json"; allc = json.load(open(cf)) if os.path.exists(cf) else {"review_pmid": pmid, "by_label": {}}
    allc["by_label"][label] = out
    with open(cf + ".tmp", "w") as fh: json.dump(allc, fh, indent=1, ensure_ascii=False)
    os.replace(cf + ".tmp", cf)
    return out


def pct(n, d): return f"{n}/{d} ({n / d:.0%})" if d else "none"

def limit_summary(res):
    """The strings without and with the limit on records that PubMed labels "Review", per review and pooled, and criterion H2."""
    name = {"A": "A", "A2": "A repeat", "B": "B", "C": "C"}; gated = [(p, r) for p, r in res.items() if r["in_gate"]]
    lim = lambda r, k: (r["arms"].get(k) or {}).get("review_limit") or {}
    def text(rows):                                                      # rows: (limit of one string, its review)
        t = lambda a: " -> ".join(str(sum(x[w][a] for x, _ in rows)) for w in ("without_it", "with_it"))
        return f"{t('records')} rec, reference reports {t('reference')} of {sum(r['reference_n'] for _, r in rows)}, included reports {t('included')} of {sum(r['n_included_indexed'] for _, r in rows)}"
    print('LIMIT   on records that PubMed labels "Review": each string without it -> with it (A and B without it = version 8 with the fix, from the same strand runs)')
    for p, r in res.items():
        cells = []
        for k in name:
            x = lim(r, k)
            if not x: continue
            if x.get("must_be_read"): cells.append(f"string {name[k]} must be read: it holds the label 'Review' in a form this script does not know (no figure without the limit), {x['with_it']['records']} rec"); continue
            cells.append(f"{name[k]} " + (f"has no such limit, {x['with_it']['records']} rec" if not x["in_string"] else text([(x, r)]) if "without_it" in x else "not scored without the limit (run without --no-rescore)")
                         + (f" (limit {x['conversation']})" if k == "C" else ""))
        print(f"        {p}  " + (" | ".join(cells) or "no string counts") + ("" if r["in_gate"] else " | outside the gate"))
    use = {k: [(lim(r, k), r, p) for p, r in gated if "without_it" in lim(r, k)] for k in name}
    print("        pooled    " + (" | ".join(f"{name[k]} " + text([u[:2] for u in use[k]]) + (f" ({len(use[k])} of {len(gated)} reviews)" if len(use[k]) < len(gated) else "") for k in name if use[k]) or "no string counts"))
    for k in "BC":
        lost = {p: len(x["reference_lost"]) for x, _, p in use[k] if x["reference_lost"]}; n = sum(r["reference_n"] for _, r, _ in use[k]); miss = len(gated) - len(use[k]); held = sum(bool(x["in_string"]) for x, _, _ in use[k])
        verdict = ("FAIL" if max(lost.values(), default=0) > 1 else f"not decided, no figure for {miss} of {len(gated)} reviews" if miss or not gated else "not tested, no string holds the limit" if not held else "FAIL" if 100 * sum(lost.values()) > n else "PASS")
        print(f"        criterion H2 on {k} (at most 1 reference report lost through the limit in any review, at most 1% pooled): the limit stands in {held} of {len(use[k])} strings; "
              f"lost {sum(lost.values())} of {n}" + (f" ({sum(lost.values()) / n:.2%}; " + ", ".join(f"{p}: {c}" for p, c in lost.items()) + ")" if lost else "") + f": {verdict}")
    for x, r, p in use["C"]:
        a, b, n = x["without_it"]["reference"], x["with_it"]["reference"], r["reference_n"]
        if n and b / n < 0.80 <= a / n: print(f"        criterion H3: string C of {p} is under 80% only because of the limit ({b} of {n}, {a} without it)")

def main():
    ap = argparse.ArgumentParser(description="Strings A, B and C of whole-flow runs: reports found and records, per review and pooled.")
    ap.add_argument("pmids", nargs="+"); ap.add_argument("--label", required=True)
    ap.add_argument("--builder-config", default=f"{HERE}/builder_config.json"); ap.add_argument("--no-rescore", action="store_true")
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--dry-root")
    a = ap.parse_args()
    rel = F.require_released(a.pmids, a.dry_run)                        # docs/run_release.json, before any file of a review is opened
    F.check_label(a.label); cfg = F.load_config(a.builder_config)
    if len(set(a.pmids)) != len(a.pmids): sys.exit("a PMID is named twice")
    wiring = {r["use"] == F.WIRING for r in rel.values()}
    if len(wiring) == 2: sys.exit(f"refused: reviews released for '{F.WIRING}' are not pooled with others; compare them on their own")
    if a.dry_run:
        for p in a.pmids: F.setup_dry(p, a.dry_root, "ok", cfg); dry_fixture(p, R.EV)
    elif a.dry_root: sys.exit("--dry-root needs --dry-run")
    ev = R.EV; res = {}
    for p in a.pmids:
        if not os.path.isdir(f"{ev}/runs/{p}"): sys.exit(f"{ev}/runs/{p} does not exist")
        with review_lock(f"{ev}/runs/{p}"): res[p] = one_review(p, a.label, cfg, ev, not a.no_rescore)
    print(f"\nWhole-flow coverage, label {a.label}: A = {cfg['arm_a_label']} (packet-fed builder), B = {a.label}_built (built from the hand-over), C = {a.label} (certified)")
    if True in wiring: print("WIRING CHECK ONLY: these reviews helped to build the frozen builder; no figure below is a result")
    cell = lambda r: f"{pct(r['found_n'], r['reference_n'])}, {r['records']} rec" if r.get("scored") else "none"
    dd = lambda d: f"-{len(d['lost'])}/+{len(d['gained'])}" if d else "n/a"
    pool = {k: [0, 0, 0] for k in "ABC"}; ok, n_failed, low, sp_a, sp_a2, sp_d, sp_all = True, 0, [], 0, 0, 0, True
    size_c = size_b = 0; no_line = []; why_not = []; old_a = []
    for p, r in res.items():
        note = []
        if r["review_failed"]: note.append(f"FAILED REVIEW ({r['run'].get('failure_state') or r['arms']['C'].get('why')})")
        note += [f for f in r["run"]["flags"]]                          # every flag of the run, certified_without_line among them
        if "certified_without_line" in r["run"]["flags"]: no_line.append(p)
        if r["arms"]["A"].get("surroundings") == NOT_CLEAN: old_a.append(p)
        if r["A_to_B"]: note.append("A to B " + r["A_to_B"]["verdict"])
        if not r["in_gate"]: note.append("reported only, outside the gate")
        for k in "AB":
            if not r["arms"][k].get("scored"): why_not.append(f"{p} string {k}: {r['arms'][k].get('why')}")
        size = r["arms"]["C"].get("size_ratio") if r["arms"]["C"].get("scored") else None
        print(f"{p}  A {cell(r['arms']['A'])} | B {cell(r['arms']['B'])} | C {cell(r['arms']['C'])} | size C {str(size) + 'x' if size is not None else 'n/a'}"
              f" | Steps 1-7 (A to B) {dd(r['steps_1_to_7'])} | Step 8 talk (B to C) {dd(r['step_8_conversation'])}" + (" | " + "; ".join(note) if note else ""))
        if r["review_failed"]: ok = False; n_failed += 1
        if not r["in_gate"]: continue
        for k in "ABC":
            v = r["arms"][k]; pool[k][1] += r["reference_n"]
            if v.get("scored"): pool[k][0] += v["found_n"]; pool[k][2] += v["records"]
        c = r["arms"]["C"]
        if c.get("scored") and c["recall"] is not None and c["recall"] < 0.80: ok = False; low.append(p)
        if c.get("scored") and r.get("size_benchmark") and not r["size_outside_target"]: size_c += c["records"]; size_b += r["size_benchmark"]
        if r["spread_of_A"]: sp_a += r["spread_of_A"]["found_A"]; sp_a2 += r["spread_of_A"]["found_A_repeat"]; sp_d += r["reference_n"]
        else: sp_all = False
    rec = {k: (pool[k][0] / pool[k][1] if pool[k][1] else None) for k in "ABC"}
    no_a = [p for p, r in res.items() if r["in_gate"] and not r["arms"]["A"].get("scored")]
    for w in why_not: print("NOTE    " + w)
    if no_a: print(f"NOTE    string A does not count for {len(no_a)} review(s): the pooled figure for A is not complete until it is built and scored")
    if no_line: print(f"NOTE    {len(no_line)} review(s) went on to Step 9 with no CERTIFY Search Strategy line ({', '.join(no_line)}): counted as failed; the string is in final_plan.txt, and the transcript should be read")
    if old_a: print(f"NOTE    string A of {len(old_a)} review(s) was built by the pipeline script, with the project's working folder and memory index in the agents' view; B and C were not. The repeat of A is the closer comparison for B")
    gated = [r for r in res.values() if r["in_gate"]]
    def pts(x, y):
        """y minus x in points, pooled over the reviews whose string x is scored; a missing C is a failed review and counts
        as 0 found, a missing A, repeat or B leaves the review out. Returns (points or None, text)."""
        use = [r for r in gated if (r["arms"].get(x) or {}).get("scored") and (y == "C" or (r["arms"].get(y) or {}).get("scored"))]
        n = sum(r["reference_n"] for r in use); f = lambda k: sum((r["arms"].get(k) or {}).get("found_n", 0) for r in use)
        if not n: return None, "n/a"
        d = round(100 * (f(y) - f(x)) / n, 1); return d, f"{d} points" + (f" (over {len(use)} of {len(gated)} reviews)" if len(use) < len(gated) else "")
    gate = ok and rec["C"] is not None and rec["C"] >= 0.90
    print("POOLED  " + " | ".join(f"{k} {pct(pool[k][0], pool[k][1])}, {pool[k][2]} rec" + (f" ({k} missing for {sum(not r['arms'][k].get('scored') for r in gated)})" if any(not r["arms"][k].get("scored") for r in gated) else "") for k in "ABC"))
    print(f"        Steps 1 to 7 (B minus A): {pts('A', 'B')[1]}; Step 8 conversation (C minus B): {pts('B', 'C')[1]}; whole flow (C minus A): {pts('A', 'C')[1]}")
    print("        size of C (tracked target 1 to 1.5x, not a gate; reviews marked size_outside_target left out): "
          + (f"{size_c} records vs benchmark {size_b} ({size_c / size_b:.2f}x)" if size_b else "no benchmark"))
    a2 = [r["arms"]["A2"] for r in gated if (r["arms"].get("A2") or {}).get("scored")]
    if a2:
        clean = all(v.get("surroundings") == F.CLEAN for v in a2)
        print(f"        A repeat ({'clean surroundings' if clean else 'surroundings differ, see compare.json'}), {len(a2)} of {len(gated)} reviews: {pct(sum(v['found_n'] for v in a2), sum(v['reference_n'] for v in a2))}, "
              f"{sum(v['records'] for v in a2)} rec; B minus A repeat: {pts('A2', 'B')[1]}; C minus A repeat: {pts('A2', 'C')[1]}")
    if sp_d and sp_all:
        spread = round(100 * abs(sp_a - sp_a2) / sp_d, 1)
        print(f"        run-to-run spread of A (two builds): {spread} points; the A to B difference is "
              + ("not distinguishable from it" if abs(pts('A', 'B')[0] or 0) <= spread else "larger than it"))
    else: print("        run-to-run spread of A: not measured for every review (string A built once)")
    print(f"        recall gate on C (pooled at least 90%, no review below 80%, no failed review): {'PASS' if gate else 'FAIL'}"
          + (f"; failed reviews: {n_failed}" if n_failed else "") + (f"; below 80%: {len(low)}" if low else ""))
    m = pts("A", "C")[0]
    print(f"        margin for the claim (C no more than 5 points below A; stated only after batch 10, over the 24 reviews): "
          + ("n/a" if m is None or no_a else f"{'inside' if m >= -5 else 'OUTSIDE'} on these reviews ({m} points)"))
    if F.documents_file(cfg): limit_summary(res)
    sys.exit(0 if gate else 1)


def dry_fixture(pmid, root):
    """Made-up included reports and a made-up 'own search' for a dry run, from the fake PubMed of run_full.py."""
    import random
    d = f"{root}/data/extraction/{pmid}"; os.makedirs(d, exist_ok=True); os.makedirs(f"{root}/runs/{pmid}", exist_ok=True)
    if not os.path.exists(f"{d}/pubmed_matches.json"):
        ids = random.Random(F._h("included" + pmid)).sample(range(F.U0, F.U0 + F.UN), 24)
        F.jdump({"review_pmid": pmid, "note": "dry-run fixture, made up", "reports": [{"index": i, "pmid": str(x)} for i, x in enumerate(ids)] + [{"index": 24, "pmid": None}]},
                f"{d}/pubmed_matches.json")
    if not os.path.exists(f"{root}/runs/{pmid}/executed_pubmed.json"):
        F.jdump({"pmid": pmid, "label": "dry-run fixture", "reported_count": None,
                 "string": '((Fake Condition[mh]) OR (alpha[tiab]) OR (beta[tiab]) OR (gamma[tiab]) OR ("condition word"[tiab])) AND '
                           '((Fake Intervention[mh]) OR (kappa[tiab]) OR (lambda[tiab]) OR (member two[tiab]) OR ("class member"[tiab]))'},
                f"{root}/runs/{pmid}/executed_pubmed.json")


if __name__ == "__main__":
    main()
