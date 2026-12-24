"""Only for the tests: second_reading.py with a made-up agent in the place of the model. The script itself runs as it is, so the messages are the real ones.

SECOND_TEST (JSON in the environment): {"log": file for start and end, "wait": seconds in each answer, "plan": {"<part>/<name>": [what the first try does, the second, ...]},
"answers": {"<part>/<name>": ["right", "wrong", ...]}}. What a try can do: ok, other_model, not_valid, technical, limit, refusal_text, bad_quotation (the first answer copies one
passage wrongly and the correction mends it), lost_quotation (one of two quotations stays wrong), no_quotation (none ever stands in the text), mismatch (facts only: the first
answer does not go with its verdict). Without an entry in "answers" everything is right.
"""
import json, os, re, sys, time
T = json.loads(os.environ["SECOND_TEST"]); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); arg = lambda k: sys.argv[sys.argv.index(k) + 1]
os.environ["STIRL4_SCRIPTS"] = f"{arg('--live')}/scripts"; import second_reading as Z, fit_check as C
NAME, PART = arg("--one").split("/"); JOB = f"{PART}/{NAME}"; m = re.search(r"/try(\d+)$", arg("--to")); todo = (T.get("plan") or {}).get(JOB, []); act = todo[int(m[1]) - 1] if len(todo) >= int(m[1]) else "ok"

class Agent:
    def __init__(self, name, run_dir, spf, mcp=None, tools=True, model=None): self.name, self.log, self.turn, self.first = name, f"{run_dir}/{name}_events.jsonl", 0, None; assert model == "claude-opus-5-5" and not tools and mcp is None
    def answer(self):
        """One answer for each entry of the message, with quotations taken from the message itself."""
        block = re.search(r"<entries>\n(.*?)\n</entries>", self.first, re.S)[1]; E = re.split(r"(?m)^(?=Entry \d+: )", block)[1:]; planned = (T.get("answers") or {}).get(JOB) or ["right"] * len(E); assert len(planned) == len(E), (JOB, len(planned), len(E)); out = []
        for i, (e, a) in enumerate(zip(E, planned), 1):
            if PART == "fit": z = {"under_1": "It does this.", "under_2": "It does that.", "quotations": [re.search(rf"  passage {k}: (.*)", e)[1] for k in (1, 2)]}
            else: z = {"where": ["D1"], "verdict": "against" if a == "right" else "held", "quotations": [re.search(r"sentence \[\d+\]: (.*)", e)[1], "The only search tool in the session was PubMed"]}
            out.append({"n": i, "answer": a, "reason": f"Planned: {a}.", **z})
        z = out[0]
        if act == "bad_quotation" and self.turn == 1 or act == "lost_quotation": z["quotations"][0] = "these words stand nowhere in the protocol at all"
        if act == "no_quotation": z["quotations"] = ["these words stand nowhere in the protocol at all"]
        if act == "mismatch" and self.turn == 1: z["answer"] = {"right": "wrong", "wrong": "right"}[z["answer"]]
        return {"entries": out}
    def send(self, message):
        time.sleep(T.get("wait", 0)); self.turn += 1; self.first = self.first or message
        broken = {"technical": "API Error: Connection refused", "limit": "You've hit your limit \u00b7 resets 8pm", "refusal_text": "API Error: the model is unable to respond to this request, which appears to violate the Usage Policy"}.get(act)
        text = broken or ("no JSON" if act == "not_valid" else json.dumps(self.answer())); wrote = "claude-opus-4-8" if act == "other_model" else Z.MODEL
        rec = {"agent": self.name, "sent": message, "returncode": int(bool(broken)), "stderr": "", "events": [{"type": "assistant", "message": {"model": wrote, "content": [{"type": "text", "text": text}]}}, {"type": "result", "is_error": bool(broken), "result": text}]}
        open(self.log, "a").write(json.dumps(rec, ensure_ascii=False) + "\n")
        if broken: raise RuntimeError(f"{self.name} turn 0 failed: ")
        return text, {}

C.R.Agent = Agent; C.F.setup_isolation = lambda dry: {"test": "no model, no working folder"}
note = lambda what: open(T["log"], "a").write(json.dumps([what, time.time(), JOB]) + "\n")
note("start")
try: code = Z.main()
finally: note("end")
sys.exit(code)
