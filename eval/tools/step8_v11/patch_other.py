"""eval-c19, after the check: three scripts of the harness that no pin covers. Run after patch_harness.py, on the copies of e18 in scripts/.
shadow.py: the comparison strings keep the two rules of eval-c19 when the string was built with them, and two strings are added, each without one of them.
compare_full.py: the settings of a string name the two rules, so that a string built with them does not count as built like one without.
protocol_check.py: an item is also found under a bold heading line ("**Item 9. Information sources**") and under a plain heading line.
Usage: python3 patch_other.py"""
import os
S = os.path.dirname(os.path.abspath(__file__)) + "/scripts/"
def patch(name, edits):
    t = open(S + name).read()
    for a, b in edits:
        assert t.count(a) == 1, (name, t.count(a), a[:100]); t = t.replace(a, b)
    open(S + name, "w").write(t); print(name, "patched")
patch("shadow.py", [
 ("""    for arm, sw in ([("no_near", docs + sure + text + ps)] if near else []) + ([("no_sure", docs + near + text + ps)] if sure else []) + ([("no_protect", docs + near + sure + text)] if ps else []) + ([("v9", docs + near + sure)] if text else []) + [("v8", [])]:""",
  """    c19 = (["--cit-all"] if (used.get("v11") or {}).get("cit_all") else []) + (["--shared"] if isinstance(used.get("v11_shared"), dict) else [])   # the two rules of eval-c19, when the string was built with them; step8_v11.py takes them only with --limit-sure and --protect-share, so no_sure and no_protect are built without them
    for arm, sw in ([("no_near", docs + sure + text + ps + c19)] if near else []) + ([("no_sure", docs + near + text + ps)] if sure else []) + ([("no_protect", docs + near + sure + text)] if ps else []) + [(f"no_{x[2:].replace('-', '_')}", docs + near + sure + text + ps + [y for y in c19 if y != x]) for x in c19] + ([("v9", docs + near + sure)] if text else []) + [("v8", [])]:"""),
 ("""    ARMS = [a for a in ("used", "no_limit", "no_near", "no_sure", "no_protect", "v9", "v8") if all(a in d["strings"] for d in D.values())]""",
  """    ARMS = [a for a in ("used", "no_limit", "no_near", "no_sure", "no_protect", "no_cit_all", "no_shared", "v9", "v8") if all(a in d["strings"] for d in D.values())]"""),
 ("""or 11 is rebuilt by step8_v11.py, which without --protect-share is version 10; no_near and no_sure keep the rule when the run used it.\"\"\"""",
  """or 11 is rebuilt by step8_v11.py, which without --protect-share is version 10; no_near and no_sure keep the rule on protected terms when the run used it.
no_cit_all and no_shared = without one of the two rules of eval-c19 (--cit-all, --shared; only when the run used them). no_near keeps both; no_sure and
no_protect are built without them, because step8_v11.py takes the two switches only with --limit-sure and --protect-share.\"\"\""""),
])
patch("compare_full.py", [
 ("""            "protect_share": (d.get("v11") or {}).get("protect_share")}   # the rule on protected terms (step8_v11.py); None when the string was built without it""",
  """            "protect_share": (d.get("v11") or {}).get("protect_share"),   # the rule on protected terms (step8_v11.py); None when the string was built without it
            "cit_all": bool((d.get("v11") or {}).get("cit_all")), "shared": isinstance(d.get("v11_shared"), dict)}   # the two rules of eval-c19"""),
])
patch("protocol_check.py", [
 ('HEAD = re.compile(r"^\\s*(?:#{1,6}\\s*|\\*\\*)?(?:Item\\s+)?(\\d{1,2})([a-d])?(?:\\s*(?:to|-|\\u2013)\\s*\\d{1,2}[a-d]?)?[.:)\\s]", re.I)',
  'HEAD = re.compile(r"^\\s*(?:#{1,6}\\s*|\\*\\*)?(?:Items?\\s+)?(\\d{1,2})([a-d])?(?:\\s*(?:to|and|-|\\u2013)\\s*\\d{1,2}[a-d]?)?[.,:)\\s]", re.I)'),
 ('        h = re.match(r"^\\s*#{1,6}\\s*(.+)", line) or re.match(r"^\\s*\\*\\*(\\d{1,2}[a-d]?\\.[^*]*)\\*\\*", line)',
  '        h = re.match(r"^\\s*#{1,6}\\s*(.+)", line) or re.match(r"^\\s*\\*\\*((?:Items?\\s+\\d{1,2}[a-d]?[ .,:]|\\d{1,2}[a-d]?[.,:]?\\s+(?=[A-Z]))[^*]*)\\*\\*", line) or re.match(r"^\\s*(Items?\\s+\\d{1,2}[a-d]?[ .,:][^\\n]*)$", line)'),
])
