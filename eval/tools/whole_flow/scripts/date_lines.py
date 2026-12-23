"""The one rule for date lines, used by score_baseline.py and run_full.py: a part of the string, joined by AND or NOT, that holds
nothing but dates and date tags is taken out. It is a date, a range of dates, "last 10 years"[dp] or y_10[Filter], or several of
them joined by OR. A single date needs a date tag; a range of years needs none. The part may stand at the outermost level, or in a
bracket that is itself joined by AND to the rest. A date in a bracket beside an OR, or in a bracket after NOT, is left in: without
it the string would mean something else. analysis/make_table.py stops at a date that is left."""
import re
TAG = r"\[(?:dp|pdat|dcr|crdt|cdat|edat|mhda|mdat|dcom|lr|ppdat|epdat|pubdate|publication date|date - [a-z]+)\]"
DAY = rf"""["“”]?\d{{4}}(?:/\d{{1,2}}(?:/\d{{1,2}})?)?["“”]?\s*(?:{TAG})?"""
END = rf"""(?:{DAY}|["“”]?(?:3000|present)["“”]?\s*(?:{TAG})?)"""
ONE = re.compile(rf"""{DAY}(?:\s*(?::|\bTO\b)\s*{END})?|["“”]?last \d+ (?:year|month|week|day)s?["“”]?\s*{TAG}|["“”]?y_\d+["“”]?\s*\[filter\]""", re.I)
SURE = re.compile(rf"""{TAG}|\[filter\]|\d["“”]?\s*(?::|\bTO\b)""", re.I)   # a tag, or a range
def parts(s):   # the outermost parts, with the operator before each
    out, d, q, cur, i = [], 0, False, "", 0
    while i < len(s):
        ch = s[i]
        if ch == '"': q = not q
        elif not q: d += (ch == "(") - (ch == ")")
        m = re.match(r"\s+(AND|NOT|OR)\s+", s[i:]) if not q and d == 0 else None
        if m: out.append(cur); out.append(m.group(1)); cur = ""; i += m.end(); continue
        cur += ch; i += 1
    return out + [cur]
def inside(x):   # the text in the bracket that encloses all of x, or None
    x, d, q = x.strip(), 0, False
    if not (x.startswith("(") and x.endswith(")")): return None
    for i, ch in enumerate(x):
        if ch == '"': q = not q
        elif not q: d += (ch == "(") - (ch == ")")
        if d == 0 and i < len(x) - 1: return None
    return x[1:-1].strip()
def is_date(x):
    x = x.strip(); y = inside(x); t = parts(x)
    if y is not None: return is_date(y)
    if len(t) > 1: return set(t[1::2]) == {"OR"} and all(is_date(z) for z in t[::2])
    return bool(ONE.fullmatch(x) and SURE.search(x))
def no_dates(s):   # (the string without its date lines, the lines taken out)
    s = " ".join(s.split()); t = parts(s); y = inside(s)
    if len(t) == 1: return no_dates(y) if y is not None else (s, [])
    keep, gone, mixed = [], [], "OR" in t[1::2]
    for op, x in zip([None] + t[1::2], t[::2]):
        joined = op == "AND" or op is None and t[1] == "AND"   # the first part is joined by the operator that follows it
        if (joined or op == "NOT") and is_date(x): gone.append(x.strip()); continue
        if joined and not mixed and inside(x) is not None:
            z, g = no_dates(x)
            if g: x = f"({z})"; gone += g
        keep += [op, x.strip()]
    return (" ".join(keep[1:]), gone) if gone and keep else (s, [])
