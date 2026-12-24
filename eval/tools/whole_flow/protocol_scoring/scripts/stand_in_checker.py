"""Only for the tests: fit_check.py with a made-up agent in the place of the model. The script itself runs as it is, so the messages are the real ones.

FIT_SET_TEST (JSON in the environment): {"log": file for start and end, "wait": seconds in each reader, "plan": {"<part>/<name>": [what the first try does, the
second, ...]}, "answers": {"<name>": {"fit": [ten answers], "contra": n, "open": n, "facts": n}}}. What a try can do: ok, other_model, not_valid, technical,
limit, refusal_text. Without an entry in "answers" a protocol gets yes ten times and counts of 0. The two readers differ from the settled answer on purpose.
"""
import json, os, re, sys, time
T = json.loads(os.environ["FIT_SET_TEST"]); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fit_check as C
arg = lambda k: sys.argv[sys.argv.index(k) + 1]
NAME, PART, OUT = sys.argv[1], arg("--parts"), arg("--out"); m = re.search(r"/try(\d+)$", OUT); todo = (T.get("plan") or {}).get(f"{PART}/{NAME}", []); act = todo[int(m[1]) - 1] if m and len(todo) >= int(m[1]) else "ok"
ME = (T.get("answers") or {}).get(NAME) or {"fit": ["yes"] * 10, "contra": 0, "open": 0, "facts": 0}; FORM = json.load(open(arg("--form"))); Q = [q["id"] for q in FORM["questions"]]; P = [p["id"] for p in FORM["open_points"]["points"]]
inside = lambda message, tag: re.findall(rf"<{tag}>\n(.*?)\n</{tag}>", message, re.S)[-1]

def fit(who, message):
    text = inside(message, "protocol"); L = [text[a:b].strip() for a, b in C.RP.pieces(text)]; L = [x for x in dict.fromkeys(L) if len(x.split()) > 4 and not x.startswith("#") and len(x) < 300]; end = who == "settler"
    n_c, n_o = (ME["contra"], ME["open"]) if end else (3, 0) if who == "reader1" else (0, 4); answers = ME["fit"] if end else ["partly"] * 10 if who == "reader1" else ["yes"] * 10; o, missing = P[:min(n_o, 2)], P[2:2 + max(0, n_o - 2)]; rest = [p for p in P if p not in o + missing]
    return {"fit": [{"id": q, "checked": ["one thing: fits"], "answer": a, "says": "It is so.", "passage_1": L[0], "passage_2": L[1], "absent": ""} for q, a in zip(Q, answers)], "contradictions": [{"says": "Both cannot hold.", "passage_1": L[2 * i], "passage_2": L[2 * i + 1]} for i in range(n_c)],
            "open_points": {"settled": rest[:-1], "open": [{"id": p, "says": "Open.", "passage": L[i]} for i, p in enumerate(o)], "missing": [{"id": p, "says": "Nothing on it."} for p in missing], "not_needed": [{"id": rest[-1], "says": "Not needed."}], "other": []}}

def facts(who, message):
    num = [(int(n), s) for n, s in re.findall(r"(?m)^\[(\d+)\] (.+)$", inside(message, "protocol")) if len(s) < 300]; k = ME["facts"]; e = lambda x, v: {"n": x[0], "kind": "work", "verdict": v, "where": ["S1"], "part": x[1], "says": "The record does not say it."}
    both = [e(x, "not held" if i % 2 else "against") for i, x in enumerate(num[:max(0, k - 1)])]; extra, odd, general = num[max(0, k - 1)], num[-1], e(num[-2], "general")
    if who == "settler": return {"facts": [e(extra, "not held" if k else "no fact"), e(odd, "no fact")]}
    return {"facts": both + [e(extra if who == "reader1" else odd, "not held"), general]}

class Agent:
    def __init__(self, name, run_dir, spf, mcp=None, tools=True, model=None): self.name, self.log = name, f"{run_dir}/{name}_events.jsonl"; assert model == C.MODEL and not tools and mcp is None
    def send(self, message):
        if self.name != "settler": time.sleep(T.get("wait", 0))
        broken = {"technical": "API Error: Connection refused", "limit": "You've hit your limit \u00b7 resets 8pm", "refusal_text": "API Error: the model is unable to respond to this request, which appears to violate the Usage Policy"}.get(act) if self.name == "reader2" else None
        text = broken or ("no JSON" if act == "not_valid" and self.name == "reader1" else json.dumps((fit if PART == "fit" else facts)(self.name, message))); wrote = "claude-opus-4-8" if act == "other_model" and self.name == "reader2" else C.MODEL
        rec = {"agent": self.name, "sent": message, "returncode": int(bool(broken)), "stderr": "", "events": [{"type": "assistant", "message": {"model": wrote, "content": [{"type": "text", "text": text}]}}, {"type": "result", "is_error": bool(broken), "result": text}]}
        open(self.log, "a").write(json.dumps(rec, ensure_ascii=False) + "\n")
        if broken: raise RuntimeError(f"{self.name} turn 0 failed: ")
        return text, {}

C.R.Agent = Agent; C.F.setup_isolation = lambda dry: {"test": "no model, no working folder"}
note = lambda what: open(T["log"], "a").write(json.dumps([what, time.time(), PART, NAME]) + "\n")
note("start")
try: code = C.main()
finally: note("end")
sys.exit(code)
