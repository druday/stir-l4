"""Counts on a finished protocol, by code: open points (GAP) by PRISMA-P item, and references without authors.
python3 protocol_check.py PROTOCOL.md [more.md ...]   Prints one JSON line per file. A method gap is a GAP under items 8 or 10 to 17."""
import json, re, sys
HEAD = re.compile(r"^\s*(?:#{1,6}\s*|\*\*)?(?:Items?\s+)?(\d{1,2})([a-d])?(?:\s*(?:to|and|-|\u2013)\s*\d{1,2}[a-d]?)?[.,:)\s]", re.I)
def check(path):
    item, gaps, refs, in_refs, out = None, [], [], False, False
    for line in open(path).read().split("\n"):
        h = re.match(r"^\s*#{1,6}\s*(.+)", line) or re.match(r"^\s*\*\*((?:Items?\s+\d{1,2}[a-d]?[ .,:]|\d{1,2}[a-d]?[.,:]?\s+(?=[A-Z]))[^*]*)\*\*", line) or re.match(r"^\s*(Items?\s+\d{1,2}[a-d]?[ .,:][^\n]*)$", line)
        if h:
            title = h[1].strip("* "); in_refs = bool(re.match(r"references?\b", title, re.I)); out = bool(re.match(r"(gaps\b|what planning found|how .*\bAI\b)", title, re.I))
            m = HEAD.match(title); item = int(m[1]) if m and 1 <= int(m[1]) <= 17 else (item if re.match(r"^\s*#{4,}", line) else None)
        m = re.match(r"^\s*(?:\*\*)?(\d{1,2})[a-d]?\.\s+\S", line)
        if m and not h and not in_refs and 1 <= int(m[1]) <= 17 and re.match(r"^\s*(?:\*\*)?\d{1,2}[a-d]?\.\s+[A-Z][^.]{2,60}\.", line): item = int(m[1])     # "13. Outcomes. ..." as a paragraph
        if in_refs and re.match(r"^\s*(?:\[?\d{1,3}[\].)])\s+\S", line): refs.append(line.strip())
        elif not out and not in_refs:
            for g in re.findall(r"GAP\**:\s*([^\n]*)", line): gaps.append({"item": item, "text": g.strip()[:200]})
    method = [g for g in gaps if g["item"] in (8, 10, 11, 12, 13, 14, 15, 16, 17)]
    bare = [r[:90] for r in refs if not re.match(r"^\s*\[?\d{1,3}[\].)]\s+(?:(?:[Vv][ao]n|[Dd]e[lnr]?|[Dd][aiu]|[Dd]os|[Ll][ae]|[Tt]e[nr]|[Ee]l|[Bb]in|d)['\u2019]? ?){0,2}[A-Z][\w'\u2019-]+(?: [A-Z][\w-]+)? [A-Z]{1,3}\b", r) and "et al" not in r[:80]]
    return {"file": path.split("/runs/")[-1], "words": len(open(path).read().split()), "gaps": len(gaps), "method_gaps": len(method), "method_gap_list": [f"{g['item']}: {g['text'][:110]}" for g in method],
            "references": len(refs), "references_without_authors": len(bare), "which": bare[:6]}
if __name__ == "__main__":
    for f in sys.argv[1:]: print(json.dumps(check(f), ensure_ascii=False))
