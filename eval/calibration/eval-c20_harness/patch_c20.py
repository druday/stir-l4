"""eval-c20, harness: two small mends. Run on copies of the eval-c19 files (rebuild.sh). Each replacement must match once.
1. rate_protocols.py, clean(): the number of an item or part is also taken off a bold label that runs into its paragraph
   ("**11a.** Jo Park will ..." and "**Item 9. Information sources.** PubMed ...") and off a plain lettered label at the start of a line ("11a. Jo Park ...").
   Until now it was taken off a "#" heading and a wholly bold line only; one protocol of batch 4 kept 11 such labels in the text the raters saw.
   The rule for what is a number is the one of the headings (LEAD): "30 day mortality" and "2.5 mg" stay.
2. protocol_check.py: a reference whose first author's surname begins with a small letter ("van Testman AB", a made-up name) was counted as a reference without authors."""
import sys
S = sys.argv[1]
def edit(f, pairs):
    t = open(f"{S}/{f}").read()
    for a, b in pairs:
        assert t.count(a) == 1, (f, t.count(a), a[:70]); t = t.replace(a, b)
    open(f"{S}/{f}", "w").write(t)
edit("rate_protocols.py", [
 ('''else f"**{bare}**"\n''', '''else f"**{bare}**" if bare.strip(" .:") else ""\n'''),      # a bold line that is a label only leaves an empty line, not "****"
 ('''(?:Items?|Steps?|Section)\\s+{NUMS}(?:\\s*[.:)\\u2013\\u2014-](?!\\d)\\s*|\\s+|$)''',
  '''(?:Items?|Steps?|Section)\\s+{NUMS}(?:\\s*[.,:)\\u2013\\u2014-](?!\\d)\\s*|\\s+|$)'''),      # "Item 9, Information sources"
 ('''NUM = r"\\d{1,2}[a-z]?(?:\\.\\d{1,2})*"''',
  '''NUM = r"\\d{1,2}(?:[a-z](?:[-\\u2013][a-z]\\b)?)?(?:\\.\\d{1,2})*"'''),      # "5a–c." is one label; before, "5a–" went and "c." stayed
 ('''LABEL = re.compile(''',
  '''RUNIN = re.compile(r"^(\\s*(?:[-*+>]\\s+)?)\\*\\*([^*\\n]+)\\*\\*(?=\\s*\\S)")      # a bold label that runs into its paragraph: "**11a.** Jo Park will ..."
PART = re.compile(r"^(\\s*)\\d{1,2}[a-d][.)]\\s+(?=\\S)")                       # a plain lettered label at the start of a line: "11a. Jo Park will ..."
LABEL = re.compile('''),
 ('''        if skip: gone[-1]["text"] += line + "\\n"
        else: keep.append(line)''',
  '''        if not h and not fence and not skip:
            m = RUNIN.match(line)
            if m and LEAD.sub("", m[2].strip(), 1) != m[2].strip() and not (m[2].strip()[-1:].isalnum() and not LEAD.sub("", m[2].strip(), 1) and re.match(r"\\s+[a-z]", line[m.end():])):      # "**Section 3** of the handbook": the subject of a sentence stays
                bare = LEAD.sub("", m[2].strip(), 1); rest = line[m.end():]; gone.append({"what": "step or item number", "text": m[2]})
                line = m[1] + (f"**{bare}**{rest}" if bare.strip(" .:") else rest.lstrip(" .:"))
            elif PART.match(line): gone.append({"what": "step or item number", "text": PART.match(line)[0].strip()}); line = PART.sub(r"\\1", line, 1)
        if skip: gone[-1]["text"] += line + "\\n"
        else: keep.append(line)'''),
])
edit("protocol_check.py", [
 ('''r"^\\s*\\[?\\d{1,3}[\\].)]\\s+[A-Z][\\w'\\u2019-]+(?: [A-Z][\\w-]+)? [A-Z]{1,3}\\b"''',
  '''r"^\\s*\\[?\\d{1,3}[\\].)]\\s+(?:(?:[Vv][ao]n|[Dd]e[lnr]?|[Dd][aiu]|[Dd]os|[Ll][ae]|[Tt]e[nr]|[Ee]l|[Bb]in|d)['\\u2019]? ?){0,2}[A-Z][\\w'\\u2019-]+(?: [A-Z][\\w-]+)? [A-Z]{1,3}\\b"'''),
])
print("patched", S)
