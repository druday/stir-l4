"""builder_config.json of e18/scripts: configuration 13 becomes configuration 14 (step8_v11.py with --protect-share 0.1), then the pins.
Run again after any change to a pinned script: only the pins change then. Configuration 13 is kept beside it as builder_config_v10.json,
with its pins renewed in the same way, so that a version 10 run can still be reported and resumed.
Usage: python3 patch_config14.py   (no argument; writes only into the scripts folder beside this file)"""
import hashlib, json, os
S = os.path.dirname(os.path.abspath(__file__)) + "/scripts/"; p = S + "builder_config.json"; old = S + "builder_config_v10.json"
t = open(p).read(); c = json.loads(t)
def edit(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:90]); t = t.replace(a, b)
def pins(text, name):
    for n, was in json.loads(text)["stage_sha256"].items():
        new = hashlib.sha256(open(S + n, "rb").read()).hexdigest()
        if new != was: text = text.replace(f'"{n}": "{was}"', f'"{n}": "{new}"'); print("pin", name, n, new[:12])
    return text
if c["config_version"] == "builder-config-13":
    if not os.path.exists(old): open(old, "w").write(t); print("configuration 13 kept as builder_config_v10.json")
    edit('"builder-config-13"', '"builder-config-14"')
    edit('use: version 10 = pipeline_v10.sh, step8_v10.py --rules frozen --fix-errors --no-reviews --near 0.75 --near-limit 0.03 --limit-sure 0.1 --spelling --covered (the same as --rules frozen10; the switches are spelled out because run_full.py reads the rules from them). Version 10 is version 9',
         "use: version 11 = pipeline_v11.sh, step8_v11.py --rules frozen --fix-errors --no-reviews --near 0.75 --near-limit 0.03 --limit-sure 0.1 --spelling --covered --protect-share 0.1 (the same as --rules frozen10 --protect-share 0.1; the switches are spelled out because run_full.py reads the rules from them). "
         "Version 11 is version 10 with one rule on protected terms: a term protected only because it is one of the team's own words, or as the heading of a further part of a concept's name, is tested for removal like any other term when it brought at least 10% of the joined records. "
         "Never tested: the best-matching heading of each concept, the main word of each concept (in any truncation, or the broader chosen word that stands in its place), and the last term of a block. It goes only if every test record is still found without it and, for a text word, no test record would then rest on headings alone. "
         "A main word that nothing protects is tested as in version 10. Configuration 14 (23 December 2026) brings this rule: the step 8 stage, the pipeline script, the report sentences (pruning_rule, rule_sentences.r84, thresholds.protect_share) and the pins. "
         "CONFIGURATION 14 IS NOT FROZEN: the rule was tested offline on stored builds and in ten live test builds (23 December 2026). step8_v11.py still writes step8_v10.json, the folder is still ensemble_v10, and without the switch the script is version 10; "
         "a build with the rule is known by the key v11 of its result and by protect_share in its manifest. New labels, a new name of the result file and new arm A labels are left for the freeze. Version 10 is version 9")
    edit('The configuration of version 9 is builder_config_v9.json. The configurations of versions 8 and 9 in this folder',
         'The configuration of version 10 is builder_config_v10.json (configuration 13 with its pins renewed); a result built without the rule on protected terms is reported with it. The configuration of version 9 is builder_config_v9.json. The configurations of versions 8, 9 and 10 in this folder')
    edit("and only then; and the same for report.near_terms and --near.", "and only then; the same for report.near_terms and --near; and that --protect-share, report.thresholds.protect_share and the sentences on protected terms in report.pruning_rule go together.")
    edit('"pipeline_name": "pipeline_v10"', '"pipeline_name": "pipeline_v11"'); edit('"pipeline_script": "pipeline_v10.sh"', '"pipeline_script": "pipeline_v11.sh"')
    edit('   "name": "step8",\n   "script": "step8_v10.py",', '   "name": "step8",\n   "script": "step8_v11.py",')
    edit('    "--spelling",\n    "--covered"\n   ],', '    "--spelling",\n    "--covered",\n    "--protect-share",\n    "0.1"\n   ],')
    edit('  "pipeline_v10.sh": "814365188d293e7e4ff5b6f5a6ecb39e3fc315ceeabe0cae1af186cbfda21761",', '  "pipeline_v11.sh": "-",')
    edit('  "step8_v10.py": "ac9433471c885cbaea5ce920a598e126d151226eca730e3711503de521c16693",', '  "step8_v11.py": "-",')
    edit("and step8_v10.py reads it from the manifests the builder itself wrote.", "and step8_v11.py reads it from the manifests the builder itself wrote.")
    edit("other_forms and covered_terms are the sentences on the two rules of version 10 (part 6); code adds the terms.",
         "other_forms and covered_terms are the sentences on the two rules of version 10 (part 6); code adds the terms. pruning_rule ends with the sentences on protected terms (--protect-share of step8_v11.py). It is printed as it stands, so the 10% in it must be the value of the switch; run_full.py checks that. "
         "The lines of part 6 that name the protected terms, with those removed, the records each had added and the note on terms that a removed word had covered, are written by code from the key v11 of the result.")
    edit('   "script": "step8_v10.py",\n   "rules": [', '   "script": "step8_v11.py",\n   "rules": [')
    edit('   "max_sure_loss": 0.1\n  },', '   "max_sure_loss": 0.1,\n   "protect_share": 0.1\n  },')
    edit("look like the test records (see the line on them below).\",",
         "look like the test records (see the line on them below). Some terms are protected: the team's own words, one subject heading for each part of a concept's name, and a main word that every search reader supported and that finds at least 90% of the test records of its concept. "
         "A protected term is tested in the same way only when it added at least 10% of the records when the blocks were first joined, and a text word among them then stays when, without it, a test record would be found only through a subject heading. "
         "Three kinds of protected term are never tested: the subject heading that matches the name of its concept best, the main word of a concept (also with another ending, and, when the main word was not added because a broader word of its block already contains it, that broader word), and the last term left for a concept. "
         "A main word that is not protected is tested like any other term, and the line on main words below says so when one was removed.\",")
    edit("some test record would be found only through a subject heading.\",", "some test record would be found only through a subject heading. A protected word that was tested is kept for the same reason, whatever it adds.\",")
t = pins(t, "builder_config.json"); json.loads(t); open(p, "w").write(t)
if os.path.exists(old): u = pins(open(old).read(), "builder_config_v10.json"); json.loads(u); open(old, "w").write(u)
print("configuration", json.loads(t)["config_version"], "written; sha256", hashlib.sha256(t.encode()).hexdigest())
