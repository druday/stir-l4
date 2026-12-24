"""Only for test_score_set.py: rate_protocols.py with a made-up agent in the place of the model. The script itself runs as it is, so the prompts are the real ones.

SCORE_SET_TEST (JSON in the environment): {"scripts": folder of rate_protocols.py, "log": file for start and end, "wait": seconds in each reader,
"plan": {"<mode>/<name>": [what the first try does, the second, ...]}}. What a try can do: ok, other_model, not_valid, words, technical, limit, refusal_text.
"""
import json, os, re, sys, time
T = json.loads(os.environ["SCORE_SET_TEST"]); sys.path.insert(0, T["scripts"])
import rate_protocols as P, run_full as F, run_stirl4 as R
out = sys.argv[sys.argv.index("--out") + 1]; m = re.search(r"/(beside|alone)/jobs/(\w+)/try(\d+)$", out)
todo = (T.get("plan") or {}).get(f"{m[1]}/{m[2]}", []) if m else []; act = todo[int(m[3]) - 1] if m and len(todo) >= int(m[3]) else "ok"

def places(message):
    """A sorting without judgement: the lines of the protocol, one after the other, under the 12 scored fields."""
    text = re.search(r"<protocol>\n(.*)\n</protocol>", message, re.S)[1].split("\n## References")[0]; got = {i: [] for i in P.NAME}; n = 0
    for line in text.split("\n"):
        if not P.bare(line)[0] or P.HEAD.match(line) or (P.TRACE.search(line) and act != "words"): continue
        if line.startswith("[[BLOCK"): got["searches"].append(line); continue
        got[P.SCORED[n % 12]].append(line); n += 1
    if act == "words": got["design"].append(next(l for l in text.split("\n") if P.TRACE.search(l)))
    return json.dumps({"fields": got})

def entries(message):
    ids = re.search(r"each of these ids, and no other: (.*?)\.\n", message)[1].split(", "); both = "<registered>" in message; L = []
    for i in ids:
        mine = re.search(rf'<field id="{i}".*?<protocol>\n(.*?)\n</protocol>', message, re.S)[1]
        L.append({"id": i, "score": 3, "line": "One line.", "missing": "a part", "strength": "none", "quote_protocol": [" ".join(mine.split("\n")[0].split()[:4])], **({"relation": "partly", "quote_registered": []} if both else {})})
    return json.dumps({"fields": L})

class Agent:
    def __init__(self, name, run_dir, spf, mcp=None, tools=True, model="sonnet"): self.name, self.dir, self.spf, self.model, self.n = name, run_dir, spf, model, 0; assert not tools and mcp is None and model == "claude-sonnet-5-5"
    def send(self, message, timeout=0):
        if self.name.startswith("reader"): time.sleep(T.get("wait", 0))
        broken = {"technical": "API Error: Connection error.", "limit": "You've hit your limit \u00b7 resets 8pm", "refusal_text": "API Error: the model is unable to respond to this request, which appears to violate the Usage Policy"}.get(act) if self.name == "reader2" else None
        text = broken or ("no JSON" if act == "not_valid" and self.name == "reader1" else (places(message) if self.n == 0 else '{"fields": {}}') if self.name == "sorter" else entries(message) if self.n == 0 else "no JSON")
        wrote = "claude-opus-4-8" if act == "other_model" and self.name == "settler" else self.model
        rec = {"agent": self.name, "turn": self.n, "system": open(self.spf).read(), "sent": message, "returncode": int(bool(broken)), "stderr": "", "events": [{"type": "system", "subtype": "init", "model": self.model}, {"type": "assistant", "message": {"model": wrote, "content": [{"type": "text", "text": text}]}}, {"type": "result", "subtype": "success", "is_error": bool(broken), "result": text, "safety_stops": 0}]}
        open(f"{self.dir}/{self.name}_events.jsonl", "a").write(json.dumps(rec) + "\n"); self.n += 1
        if broken: raise RuntimeError(f"{self.name} turn 0 failed: ")
        return text, {}

R.Agent = Agent; F.setup_isolation = lambda dry: {"test": "no model, no working folder"}
note = lambda what: open(T["log"], "a").write(json.dumps([what, time.time(), os.getpid(), sys.argv[1:]]) + "\n")
note("start")
try: P.main()
finally: note("end")
