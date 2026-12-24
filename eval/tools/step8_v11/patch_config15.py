"""builder_config.json of e26/scripts: configuration 14 becomes configuration 15 (step8_v11.py with --cit-all and --shared), the pipeline
script gets the two switches, then the pins. Run again after any change to a pinned script: only the pins change then. builder_config_v10.json
keeps its text and gets its pins renewed in the same way, so that a version 10 result can still be reported.
Usage: python3 patch_config15.py   (no argument; writes only into the scripts folder beside this file)"""
import hashlib, json, os
S = os.path.dirname(os.path.abspath(__file__)) + "/scripts/"; p = S + "builder_config.json"; old = S + "builder_config_v10.json"; sh = S + "pipeline_v11.sh"
t = open(p).read(); c = json.loads(t)
def edit(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:90]); t = t.replace(a, b)
def pins(text, name):
    for n, was in json.loads(text)["stage_sha256"].items():
        new = hashlib.sha256(open(S + n, "rb").read()).hexdigest()
        if new != was: text = text.replace(f'"{n}": "{was}"', f'"{n}": "{new}"'); print("pin", name, n, new[:12])
    return text
if c["config_version"] == "builder-config-14":
    edit('"builder-config-14"', '"builder-config-15"')
    edit('--spelling --covered --protect-share 0.1 (the same as --rules frozen10 --protect-share 0.1; the switches are spelled out because run_full.py reads the rules from them). ',
         '--spelling --covered --protect-share 0.1 --cit-all --shared (the same as --rules frozen10 --protect-share 0.1 --cit-all --shared; the switches are spelled out because run_full.py reads the rules from them). '
         'Configuration 15 (24 December 2026, eval-c19) adds two rules of step8_v11.py, each a switch that is off by default. --cit-all: a limit that loses no test record at all may meet the minimum of test records found through citations over all test records, '
         'where before only the part set aside for choosing limits counted. --shared: when the same term stands in two concepts, or a subject heading searched with its narrower headings finds every record of a heading of another concept, the smallest change is tried '
         '(the heading without its narrower headings, or the term taken out of one of the two concepts) and kept only if it passes the test of a limit; a protected term, a term that is never tested and the last term of a block stay. '
         'It brings the step 8 stage, the pipeline script, report.narrowing_rule (test 3), report.shared_terms, the sentence on pruning (report.rule_sentences.r85) and the pins. A build with these rules is known by the key cit_all inside v11 and the key v11_shared of its result, and by cit_all and shared in its manifest. '
         'CONFIGURATION 15 IS NOT FROZEN: both rules were replayed on the 23 stored builds of epoch 3 (24 December 2026). ')
    edit('    "--protect-share",\n    "0.1"\n   ],', '    "--protect-share",\n    "0.1",\n    "--cit-all",\n    "--shared"\n   ],')
    edit("and the limit loses at most {max_loss} of these (one loss is always allowed). Test 3 is needed",
         "and the limit loses at most {max_loss} of these (one loss is always allowed); a limit that loses no test record at all also passes this test when at least {min_citation} of all test records came that way. Test 3 is needed")
    edit('  "other_forms": "', '  "shared_terms": "A term that satisfies two concepts at once. When the same term stands in two concepts, or a subject heading of one concept finds every record of a subject heading of another concept only because it is searched with its narrower headings, '
         'the second concept asks nothing of the records this term finds. The builder then tries the smallest change, the heading without its narrower headings or the term taken out of one of the two concepts, and keeps the change only if it passes the four tests of a limit (part 5), '
         'on the search as it stands after the terms above were removed. A protected term, the main word of a concept and the last term of a concept are never changed.",\n  "other_forms": "')
    edit("No test record is given up for a smaller search: a term is removed only if the search still finds every test record it found before, whichever part it belongs to.",
         "Only a limit of part 5 and a change for a term that satisfies two concepts may lose a test record; part 5 and the lines on such a term above say how each was judged. No test record is given up when terms are pruned: in the pruning at the top of this part a term is removed only if the search still finds every test record it found before, whichever part it belongs to.")
    edit("Version 11 is version 10 with one rule on protected terms:", "Version 11 began, with configuration 14, as version 10 with one rule on protected terms:")
    edit("and that --protect-share, report.thresholds.protect_share and the sentences on protected terms in report.pruning_rule go together. ",
         "that --protect-share, report.thresholds.protect_share and the sentences on protected terms in report.pruning_rule go together; and that --cit-all goes with the last clause of test 3 in report.narrowing_rule and --shared with report.shared_terms, each both ways. ")
    edit("other_forms and covered_terms are the sentences on the two rules of version 10 (part 6); code adds the terms. ",
         "other_forms and covered_terms are the sentences on the two rules of version 10 (part 6); code adds the terms. shared_terms is the sentence on a term that satisfies two concepts (part 6, --shared of step8_v11.py); code adds one line for each case. The last clause of test 3 in narrowing_rule goes with --cit-all. ")
    u = open(sh).read(); a = "--spelling --covered --protect-share 0.1\n"; assert u.count(a) == 1, u.count(a)
    u = u.replace(a, "--spelling --covered --protect-share 0.1 --cit-all --shared\n")
    a = "# truncation, or the last term of its block).\n"; assert u.count(a) == 1, u.count(a)
    u = u.replace(a, "# truncation, or the last term of its block; and, new with eval-c19, with two switches: --cit-all, a limit that loses no\n# test record at all may meet the minimum of citation-found test records over all test records, and --shared, a term\n"
                     "# that satisfies two AND-ed concepts is changed in the smallest way when the change passes the test of a limit).\n")
    a = "# v11 of its result and by protect_share in its manifest.\n"; assert u.count(a) == 1, u.count(a)
    u = u.replace(a, "# v11 of its result and by protect_share in its manifest; one with the two rules of eval-c19 also by cit_all inside v11,\n# by the key v11_shared, and by cit_all and shared in its manifest.\n")
    open(sh, "w").write(u); print("pipeline_v11.sh: the two switches added")
t = pins(t, "builder_config.json"); json.loads(t); open(p, "w").write(t)
if os.path.exists(old): v = pins(open(old).read(), "builder_config_v10.json"); json.loads(v); open(old, "w").write(v)
print("configuration", json.loads(t)["config_version"], "written; sha256", hashlib.sha256(t.encode()).hexdigest())
