"""A proposed limit whose words begin with NOT (rule R11-2 of builder version 11): one stand-in build that holds five made-up
limits, with the switch off and on. It uses the machinery of test_offline_fake.py: the real main() of step8_v10.py and
step8_v11.py, PubMed replaced by a stand-in (the numbers mean nothing). No network, no model. From the check of eval-c18."""
import json, os, sys
sys.dont_write_bytecode = True
E18 = "work/e18"
sys.path.insert(0, E18); sys.path.insert(0, f"{E18}/scripts")
import test_offline_fake as T
p = sys.argv[1] if len(sys.argv) > 1 else "39379104"
EXTRA = [
 {"id": "X1", "kind": "design", "protocol_quote": "made up: leaves out reviews and comments", "block": 'NOT ("Review"[pt] OR "Editorial"[pt] OR "Comment"[pt])'},
 {"id": "X2", "kind": "population", "protocol_quote": "made up: lower case and a space before it", "block": ' not (letter[pt])'},
 {"id": "X3", "kind": "outcome", "protocol_quote": "made up: a word that begins with the letters n, o, t", "block": 'Notch[tiab] OR "notch signaling"[tiab]'},
 {"id": "X4", "kind": "population", "protocol_quote": "made up: NOT inside brackets", "block": '(NOT review[pt])'},
 {"id": "X5", "kind": "population", "protocol_quote": "made up: the humans limit under another kind", "block": 'NOT (animals[mh] NOT humans[mh])'},
]
NEG, ok, bad = {"X1", "X2", "X4", "X5"}, 0, 0
def check(what, cond):
    global ok, bad
    ok += bool(cond); bad += not cond
    if not cond: print("  FAILED:", what)
root0 = T.root
def root(pp, tag):
    r = root0(pp, tag); f = f"{r}/runs/{pp}/optional_v6/optional.json"; o = json.load(open(f))
    o["elements"] = EXTRA + list(o["elements"]); json.dump(o, open(f, "w"), indent=1); return r
T.root = root
out = {}
for name, tag, extra in (("step8_v10", "not_v10", []), ("step8_v11", "not_v11_off", []), ("step8_v11", "not_v11_zero", ["--protect-share", "0"]), ("step8_v11", "not_v11_on", ["--protect-share", "0.1"])):
    out[tag] = T.run(name, p, tag, extra)
check("without the switch, and with --protect-share 0, step8_v11.py writes what step8_v10.py writes", out["not_v10"] == out["not_v11_off"] == out["not_v11_zero"])
off, on = json.loads(out["not_v11_off"]["result"]), json.loads(out["not_v11_on"]["result"])
d_on = {d["id"]: d for d in on["decisions"]}
for i in sorted(NEG):
    d = d_on.get(i) or {}
    check(f"{i}: not tested and not added with the switch on", d.get("added") is False and str(d.get("note") or "").startswith("not tested: ") and "cut" not in d and "all_lost" not in d)
check("X3 (a word that begins with the letters n, o, t) is tested as any limit", "cut" in (d_on.get("X3") or {}))
check("the log names the rule once for each such limit", sum("R11-2" in l for l in out["not_v11_on"]["log"].split("\n")) == len(NEG))
check("no such limit is in the string", " AND NOT" not in " ".join(on["string"].split()) and not any(" ".join(e["block"].split()) in " ".join(on["string"].split()) for e in EXTRA if e["id"] in NEG and e["id"] != "X5"))
# the figures of the other limits may differ: a limit added with the switch off changes the search the later ones are tested on
check("the other limits are decided with the switch off and on", sorted(d["id"] for d in off["decisions"] if d["id"] not in NEG) == sorted(d["id"] for d in on["decisions"] if d["id"] not in NEG))
print(f"checks passed {ok}, failed {bad}"); sys.exit(1 if bad else 0)
