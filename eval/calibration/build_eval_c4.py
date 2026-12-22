"""Build calibration version eval-c4 from eval-c3 by checked edits (evaluation branch only).

The edits are in eval-c4_edits.json: drafted by a synthesis agent from five per-review diagnoses and revised by an
adversarial checker (generality, conflicts, size). Each old text must match exactly once. A guard refuses any edit
that contains a term from an evaluation review. Usage: python3 eval/calibration/build_eval_c4.py
"""
import hashlib, json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
P = HERE.parents[1] / "release/1.0/STIR-L4_prompt_v1.0.txt"
s = P.read_text()
FORBIDDEN = r"statin|exercis|arterial stiff|metabolic syndrome|peripheral arter|pulse wave|ankle.brachial|warfarin|anticoagul|" \
            r"atrial fibrill|dabigatran|rivaroxaban|apixaban|edoxaban|haemorrhag|hemorrhag|intracerebral|craniotom|" \
            r"orthostatic|hypotension|heat stress|thermoregul|core temperature|network meta"
for e in json.load(open(HERE / "eval-c4_edits.json")):
    hit = re.search(FORBIDDEN, e["new"], re.I)
    assert not hit, f"{e['id']}: review-specific term {hit.group(0)!r}"
    assert s.count(e["old"]) == 1, f"{e['id']}: expected one match (found {s.count(e['old'])})"
    s = s.replace(e["old"], e["new"])
P.write_text(s)
print(P, hashlib.sha256(s.encode()).hexdigest(), len(s.split()), "words")
