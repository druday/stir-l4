"""The one rule for date lines, used by score_baseline.py and run_full.py: a part of the string, joined by AND at the outermost level,
that holds nothing but dates and date tags is taken out."""
import re
TAG = r"\[(dp|pdat|dcr|crdt|cdat|edat|mhda|dcom|lr|ppdat|epdat|date - [a-z]+)\]"
DATE = re.compile(rf"""^\(*\s*(["“”]?\d{{4}}(/\d{{1,2}}(/\d{{1,2}})?)?["“”]?\s*({TAG})?\s*(:|TO)?\s*)+(["“”]?(3000|present)["“”]?\s*({TAG})?)?\s*\)*$""", re.I)
def parts(s):   # the outermost AND parts, with the operator before each
    out, d, q, cur, i = [], 0, False, "", 0
    while i < len(s):
        ch = s[i]
        if ch == '"': q = not q
        elif not q: d += (ch == "(") - (ch == ")")
        m = re.match(r"\s+(AND|NOT|OR)\s+", s[i:]) if not q and d == 0 else None
        if m: out.append(cur); out.append(m.group(1)); cur = ""; i += m.end(); continue
        cur += ch; i += 1
    return out + [cur]
def no_dates(s):
    s = " ".join(s.split()); t = parts(s)
    if len(t) == 1 and s.startswith("(") and s.endswith(")"): t = parts(s[1:-1])
    keep = [t[0]]; gone = []
    for op, x in zip(t[1::2], t[2::2]):
        if op == "AND" and DATE.match(x.strip()) and re.search(TAG, x, re.I): gone.append(x.strip())
        else: keep += [op, x]
    if op_first := (len(t) > 2 and DATE.match(t[0].strip()) and re.search(TAG, t[0], re.I) and t[1] == "AND"): gone.append(t[0].strip()); keep = keep[2:]
    return " ".join(x.strip() for x in keep), gone
