"""Checks of configuration 15 and of the builder report with the rule on protected terms. No network, no key, no model.

  python3 final_report_check.py dump SCRIPTS CONFIG OUT.json   the builder report of every stored build of epoch 2 (its stored step 8
                                                               result), by the run_full.py of SCRIPTS under CONFIG; used to compare two versions
  python3 final_report_check.py report ROOT PMID [CONFIG]      the builder report of the build in ROOT (a builder root, for example of a live test build
                                                               under builds/), by the run_full.py of the scripts folder beside this file; CONFIG defaults to builder_config.json
  python3 final_report_check.py [PMID]                         all checks on the scripts folder beside this file; prints part 6 of the report of PMID (default 35236664)
                                                               from the result that step8_v11.py wrote in the stand-in test (tmp_fake/v11_on)

Reads the stored builds under live/epoch2/runs only. Writes only under tmp_final/ beside this file (and OUT.json).
Run test_offline_fake.py first: the reports with the rule on are written from its results."""
import copy, json, os, re, shutil, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); TMP = f"{HERE}/tmp_final"
os.environ["STIRL4_NCBI_KEYFILE"] = os.devnull; os.environ.pop("NCBI_API_KEY", None); os.environ["STIRL4_EUTILS_LOCK"] = f"{TMP}/eutils.lock"
E = "work/live/epoch2"; L = "full_eval-c12_e2"
ORDER = [x.strip() for x in open(f"{E}/order.txt") if x.strip() and os.path.isdir(f"{E}/runs/{x.strip()}/{L}/builder_root/runs/{x.strip()}")]
handover = lambda p: json.load(open(f"{E}/runs/{p}/{L}/handover.json"))
cap_of = lambda p: json.load(open(f"{E}/runs/{p}/{L}/manifest.json"))["pubmed_cap"]

def part6(rep):
    lines = rep.split("\n"); return lines[lines.index("6. TERMS ADDED, KEPT AND REMOVED"):lines.index("7. SIZE")]

if len(sys.argv) > 1 and sys.argv[1] == "dump":
    scripts, config, out = sys.argv[2:5]; sys.path.insert(0, scripts); import run_full as F
    cfg = F.load_config(config); reps = {}
    for p in ORDER:
        try: reps[p] = F.builder_report(cfg, F.builder_paths(cfg, f"{E}/runs/{p}/{L}/builder_root", p), handover(p), cap_of(p), 7)
        except F.Stop as e: reps[p] = "REFUSED: " + " | ".join(map(str, e.args))
    json.dump(reps, open(out, "w"), indent=1); print(f"{len(reps)} reports by {scripts}/run_full.py under {os.path.basename(config)} -> {out}"); sys.exit(0)

S = f"{HERE}/scripts"; sys.path.insert(0, S); import run_full as F
if len(sys.argv) > 1 and sys.argv[1] == "report":
    root, p = os.path.abspath(sys.argv[2]), sys.argv[3]; cfg = F.load_config(sys.argv[4] if len(sys.argv) > 4 else f"{S}/builder_config.json")
    try: print(F.builder_report(cfg, F.builder_paths(cfg, root, p), handover(p), cap_of(p), cfg.get("n_readers", 7)))
    except F.Stop as e: sys.exit("no report: " + " | ".join(map(str, e.args)))
    sys.exit(0)
OK = [0, 0]
def check(name, got, want=True):
    good = got == want; OK[not good] += 1; print(f"  {'ok  ' if good else 'FAIL'} {name}" + ("" if good else f"\n         got  {got}\n         want {want}"))
def refused(f, *a):
    try: f(*a); return None
    except SystemExit as e: return str(e.code)
    except F.Stop as e: return " | ".join(map(str, e.args))

print("1. The two configurations")
for name in ("builder_config.json", "builder_config_v10.json"):
    cfg = F.load_config(f"{S}/{name}"); h = F.script_hashes(cfg, None); pc = F.pipeline_check(cfg); st = F.step8_stage(cfg)
    print(f"  {name}: {cfg['config_version']}, {cfg['pipeline_script']}, {st['script']}, rules {F.rules_switched_on(cfg)}, --protect-share {F.protect_value(cfg) or 'off'}")
    check(f"{name}: load_config accepts it", True)
    check(f"{name}: every stage is a line of {cfg['pipeline_script']}, and the script holds no other command", [pc["match"], pc["missing"], pc["not_in_configuration"]], [True, [], []])
    check(f"{name}: every pinned file is the pinned file ({len(cfg['stage_sha256'])} pins)", F.stage_pin_problems(cfg, h), [])
    check(f"{name}: the thresholds of the report are those of {st['script']}", F.thresholds_check(cfg)["verified"])
c14 = json.load(open(f"{S}/builder_config.json")); os.makedirs(f"{TMP}/cfg", exist_ok=True)
def variant(tag, change):
    c = copy.deepcopy(c14); change(c); f = f"{TMP}/cfg/{tag}.json"; json.dump(c, open(f, "w"), indent=1); return f
st8 = lambda c: next(s for s in c["stages"] if s["name"] == "step8")
def no_switch(c): sw = st8(c)["switches"]; i = sw.index("--protect-share"); del sw[i:i + 2]
def other_share(c): sw = st8(c)["switches"]; sw[sw.index("--protect-share") + 1] = "0.2"
def no_sentence(c): c["report"]["pruning_rule"] = c["report"]["pruning_rule"].split(" Some terms are protected")[0]
for tag, ch, part in (("no_switch", no_switch, "go together"), ("other_share", other_share, "go together"), ("no_threshold", lambda c: c["report"]["thresholds"].pop("protect_share"), "go together"),
                      ("no_sentence", no_sentence, "go together"), ("other_script", lambda c: st8(c).update(script="step8_v10.py"), "written for")):
    why = refused(F.load_config, variant(tag, ch)); check(f"configuration 15 with {tag.replace('_', ' ')}: refused ({(why or 'ACCEPTED')[-150:]})", bool(why and part in why))

print("2. The line on the main word of each concept (rule_facts), made-up records")
num = {"A": "concept 1", "B": "concept 2", "C": "concept 3", "D": "concept 4", "E": "concept 5"}
v8 = {"v7_pass_removed": [["B", "b[tiab]", 50], ["E", "e[tiab]", 9]], "r82_text_anchors": [
      {"concept": "A", "term": "a[tiab]", "added": False, "in_final_string": True}, {"concept": "B", "term": "b[tiab]", "added": False, "in_final_string": False},
      {"concept": "C", "term": "c[tiab]", "added": False, "in_final_string": False, "left_out_as_covered": True}, {"concept": "D", "term": '"d"[tiab]', "added": False, "in_final_string": False},
      {"concept": "E", "term": "e[tiab]", "added": True, "in_final_string": False}]}
res0 = {"merged_forms": [["D", "d[tiab]", ['"d"[tiab]'], None]], "final_terms": {"A": ["a[tiab]"], "B": [], "C": [], "D": ["d[tiab]"], "E": []}, "words_dropped_no_evidence": []}
check("in the search; removed by the pass; covered; merged with its other form; added and removed again", F.rule_facts("r82", v8, num, res0),
      'Here: concept 1: a[tiab] was already in the block; concept 2: b[tiab] was already in the block, and was removed in part 6; concept 3: c[tiab] was already in the block, and is not written in the search because another term covers it; '
      'concept 4: "d"[tiab] was already in the block, and stands in the search as d[tiab]; concept 5: e[tiab] was missing and was ADDED, and was removed again in part 6.')
check("not in the final search and no reason on record: said as such, with no reason made up", F.rule_facts("r82", {"r82_text_anchors": [v8["r82_text_anchors"][3]]}, num, {"final_terms": {"D": []}}),
      'Here: concept 4: "d"[tiab] was already in the block, and is not in the final search.')
check("dropped as a word that found no test record (also listed in part 6)", F.rule_facts("r82", {"r82_text_anchors": [v8["r82_text_anchors"][3]]}, num, {"final_terms": {"D": []}, "words_dropped_no_evidence": [["D", '"d"[tiab]']]}),
      'Here: concept 4: "d"[tiab] was already in the block, and was removed in part 6.')
check("removed by the pass and added again in another written form (part 6 then lists it as added, not as removed)",
      F.rule_facts("r82", {"v7_pass_removed": [["B", "b-c[tiab]", 50]], "r82_text_anchors": [{"concept": "B", "term": "b-c[tiab]", "added": False, "in_final_string": False}]}, num, {"final_terms": {"B": ["x[tiab]", "b c[tiab]"]}}),
      'Here: concept 2: b-c[tiab] was already in the block, and stands in the search as b c[tiab].')
check("removed by the pass and added again in the same form: it is in the search, nothing more is said",
      F.rule_facts("r82", {"v7_pass_removed": [["B", "b[tiab]", 50]], "r82_text_anchors": [{"concept": "B", "term": "b[tiab]", "added": False, "in_final_string": True}]}, num, {"final_terms": {"B": ["b[tiab]"]}}),
      'Here: concept 2: b[tiab] was already in the block.')

inside = {"r82_text_anchors": [{"concept": "A", "term": '"hearing loss"[tiab]', "added": False, "inside_chosen_term": "hearing[tiab]"}]}
check("a main word not added because a broader term covers it: the broader term is in the search", F.rule_facts("r82", inside, num, {"final_terms": {"A": ["hearing[tiab]"]}}), 'Here: concept 1: "hearing loss"[tiab] is already covered by the broader hearing[tiab].')
check("the same, and the broader term was removed: the report does not say that the main word is covered", F.rule_facts("r82", {**inside, "v7_pass_removed": [["A", "hearing[tiab]", 900]]}, num, {"final_terms": {"A": ["deaf*[tiab]"]}}),
      'Here: concept 1: "hearing loss"[tiab] was not added because the broader hearing[tiab] was in the block, and hearing[tiab] was removed in part 6.')
check("the same, and the broader term is left out because a third term covers it", F.rule_facts("r82", inside, num, {"final_terms": {"A": ["hear*[tiab]"]}, "v10": {"r103_covered_terms": {"terms": [["A", "hearing[tiab]", "hear*[tiab]"]]}}}),
      'Here: concept 1: "hearing loss"[tiab] was not added because the broader hearing[tiab] was in the block, and hearing[tiab] is not written in the search because hear*[tiab] covers it.')
print("3. Reports from the results of the stand-in test (step8_v11.py, real main(), PubMed replaced)")
def root_of(tag, p):
    r = f"{TMP}/roots/{tag}_{p}"; shutil.rmtree(r, ignore_errors=True); shutil.copytree(f"{HERE}/tmp_fake/{tag}/{p}", r); os.rename(f"{r}/runs/{p}/out", f"{r}/runs/{p}/ensemble_v10"); return r
def report(cfg, tag, p): return F.builder_report(cfg, F.builder_paths(cfg, root_of(tag, p), p), handover(p), cap_of(p), 7)
cfg14, cfg10 = F.load_config(f"{S}/builder_config.json"), F.load_config(f"{S}/builder_config_v10.json"); show = sys.argv[1] if len(sys.argv) > 1 else "35236664"
done, named, offer, once, first, new = 0, 0, 0, 0, 0, {}
for p in ORDER:
    why = refused(report, cfg14, "v15_on", p)
    if why: print(f"  {p}: refused: {why}"); continue
    rep = report(cfg14, "v15_on", p); res = json.load(open(f"{TMP}/roots/v15_on_{p}/runs/{p}/ensemble_v10/step8_v10.json")); done += 1
    six = part6(rep); mine = [x for x in six if x.startswith("- Protected and")]; new[p] = six
    gone = [(c, t, n) for c, t, n, w in res["v11"]["terms"] if w == "removed"]; ids = list(res["final_terms"])
    named += all(f"{t} (concept {ids.index(c) + 1}, {n} record" in mine[2].split("Kept, because")[0] for c, t, n in gone) and len(mine) == 3 and not any(x.startswith("- Never removed") for x in six)
    offer += ("They are also in the list of removed terms at the top of this part." in mine[2]) == bool(gone)
    asread = lambda c, t: (c, re.sub(r"[-\s]+", " ", t.replace('"', "").lower()).strip()); back = {asread(*x[:2]) for x in ((res.get("v10") or {}).get("r102_other_forms") or {}).get("terms") or []}
    first += all([c, t] in [z[:2] for z in res["v8"]["v7_pass_removed"]] and asread(c, t) not in back for c, t, n in gone)
    listed = sum(len(re.findall(r"\(concept \d+, (?:\d+ records?|not measured)\)", x)) for x in mine); once += listed == sum(t in res["final_terms"][c] or w == "removed" for c, t, n, w in res["v11"]["terms"])
check(f"configuration 15, result with the rule: a report in {done} of {len(ORDER)} builds", done, len(ORDER))
check(f"every removed protected term is named with its records under REMOVED, the three new lines are there and the old sentence is not: {named} of {done}", named, done)
check(f"the offer to put a word back stands exactly where a protected term was removed: {offer} of {done}", offer, done)
check(f"every removed protected term is also among the terms of the first line of part 6 (removed by the pass, and not added again in another form): {first} of {done}", first, done)
check(f"every protected term that is written or was removed stands once in the three lines: {once} of {done}", once, done)
why = refused(report, cfg14, "v11_on", show); check(f"configuration 15, result with the rule on protected terms and without the two new switches: refused ({(why or 'ACCEPTED')[:110]})", bool(why and "without --cit-all" in why))
why = refused(report, cfg14, "v11_off", show); check(f"configuration 15, result without the rule: refused ({(why or 'ACCEPTED')[:120]})", bool(why and "--protect-share off" in why))
why = refused(report, cfg10, "v11_on", show); check(f"configuration of version 10, result with the rule: refused ({(why or 'ACCEPTED')[:120]})", bool(why and "--protect-share 0.1" in why))
old = [x for x in part6(report(cfg10, "v11_off", show)) if x.startswith("- Never removed")]
check("configuration of version 10, result without the rule: the sentence of version 10, word for word", len(old) == 1 and old[0].startswith(F.OWN_V10) and not any(x.startswith("- Protected and") for x in part6(report(cfg10, "v11_off", show))))
res = json.load(open(f"{TMP}/roots/v11_on_{show}/runs/{show}/ensemble_v10/step8_v10.json")); z = next((z for z in res["v11"]["terms"] if z[3] == "removed"), None)
if z: res["final_terms"][z[0]].append(z[1])                                                                    # a removed term put into the final terms
else: z = next(z for z in res["v11"]["terms"] if z[1] in res["final_terms"][z[0]]); z[3] = "removed"           # no term was removed in this build: a written one recorded as removed
c, t = z[0], z[1]
num = {k: f"concept {i}" for i, k in enumerate(res["final_terms"], 1)}
why = refused(F.protected_lines, res, [], num); check(f"a result that records {t} as removed and holds it in its final terms: refused", bool(why and "holds it in its final terms" in why))
print(f"\n4. Part 6 of the builder report of {show}, configuration 15, from the stand-in result of step8_v11.py --protect-share 0.1")
print("\n".join(new[show]))
print(f"\nchecks passed {OK[0]}, failed {OK[1]}"); sys.exit(bool(OK[1]))
