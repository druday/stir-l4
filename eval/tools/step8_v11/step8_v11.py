"""Step 8 builder v11: version 10 plus one rule on protected terms, behind a switch; and, with eval-c19, two further rules behind
switches of their own, --cit-all (R11-3) and --shared (R11-4). Both are refused without --protect-share and --limit-sure. They
are described at the two switches and in the comment above the block "R11-4". Without them the script is what it was.

This file is a copy of step8_v10.py. Without --protect-share (default 0) it makes the decisions of version 10 and writes the
same string and the same result: the result file keeps its name, step8_v10.json, the log and the manifest still say v10,
and the manifest differs only in the hash of this script. The rule was specified on 23 December 2026 on the stored builds
of the 49 training reviews of epoch 2, after their strings had been scored, so results on those reviews are no unbiased
test of it. When this file was written, it had not been run against PubMed.

--protect-share S (R11-1). A protected term must pay its way. A term that is protected only because it is one of the team's
   own words (R2, a word of the packet), or as the heading of a further part of a concept's name, is tested for removal in
   the v7 pass like any other term and in the same order, costliest first, when it brought at least the share S of the
   joined records. Its cost is the stored one (the records the joined blocks lose without it), set against their stored
   total. Never tested: for each concept the one heading that matches its name best (among equals the heading of the first
   alternative), the main word of the concept as R8-2 works it out, whether or not it meets the protection bar, also under
   another truncation (influenza and influenza*), and the last term of a block. The main word is fixed by decision of the
   study lead (23 December 2026): it is the route to records that have no subject headings yet, which the stored test
   records cannot show. A term is fixed in its own concept only; where it also stands in the block of another concept it
   is tested there like any other protected term. A main word that nothing protects (no word of the packet, and under the
   bar) is no protected term: the pass tests it as version 10 does, and can remove it.
   The term goes only if the string still finds every reader test record it found before and, for a text word, no test
   record of the word would then be found in its concept through headings alone. That is the test of R8-4, applied here
   whatever the word costs. The rule needs the main word of R8-2, the test of R8-4 and the keeping of every test record
   (R8-5), so the switch is refused without r82, r84 and r85. R9-2 (--near) does not hold such a term, and R10-2
   (--spelling) does not add a term again that this rule removed. R6 and the R8-1 passes treat protected terms as before.
   R5: a protected term that was written in two forms has a stored cost measured beside its own second form, which is 0;
   with the rule on, and unless the term is fixed, its cost is measured again (one PubMed count each), as version 10 does
   for a term that is not protected. No other cost is measured again. Reason for the rule: in the 49 builds a few protected
   single words brought most of the records (vaccination[tiab] 40% of the joined records of 35236664, oxygen[tiab] 63%
   of those of 41509613), and no test record needed them. A second clause, which would remove a protected term that
   finds no test record and brought at least 1%, was left out: the test records cannot say that such a term is safe to drop.
   Recorded with the switch on: the key "v11" of the result (the share, the number of records that makes it, every
   protected term of the joined blocks with its cost and what was done with it, and the costs measured again) and
   protect_share in the manifest.

What follows is the text of step8_v10.py.

Step 8 builder v10: version 9 plus two rules on how the search is written, each behind a switch.

This file is a copy of step8_v9.py. With the two switches off it makes the decisions of version 9 and writes the same
string. Version 10 is --rules frozen10, that is --rules frozen9 with --spelling and --covered. Both rules were designed on
23 December 2026 (UTC) on the version 9 strings of 36 training reviews (batches 1 to 7); their criteria were written down first.

--spelling (R10-2). When a text word or phrase stays in the string, its British or American spelling, its form with or
   without a hyphen (SGLT-2 and SGLT2), and its singular or plural form are added, if a search reader had proposed that form
   and it brings records. Reason: the trimming removed fiber[tiab] and kept fibre[tiab], because no test record needed both.
   The forms are recognised by fixed letter patterns (spelling.py), within one concept and one field. PubMed reads a hyphen
   as a space, so a form that differs in that only is not counted. Results on the 36 reviews: TEST_RESULTS.md.
--covered (R10-3). As the last change, a text term is left out when another text term of the same concept covers it by its
   wording ("insulin resistance" beside insulin). Three checks: PubMed finds no record with the term and without the other
   one, the same number of records for the whole string, and the same test records. It changes no result. Reason: about one
   term in eight was covered, and a shorter line is easier to check.
A rule that stops trimming once the search is small (R10-1) was tested as well and not taken: it brought 0.33 points of
mean recall for a typical size of 1.41 instead of 1.27.
The result file is step8_v10.json. It keeps every key of step8_v9.json and adds "v10".

What follows is the text of step8_v9.py.

Step 8 builder v9: version 8 plus one fix and three new rules, each behind a switch.

This file is a copy of step8_v8.py. With the switches off it makes the decisions of step8_v8.py, and its strings find the same
records; they are written in another layout (see below). Version 9 is
--rules frozen9, that is the frozen rules of version 8 (r82,r83,r84,r85) with --fix-errors, --no-reviews and
--near 0.75 --near-limit 0.03 --limit-sure 0.1. The design, the evidence and the acceptance criteria of the first two were written on 22 December 2026,
before this file; those of --near and --limit-sure on 23 December 2026 (UTC), before those rules were scored on the builds that
decide on them.

--fix-errors. In v8 any error object in PubMed's answer made a narrowing element untestable, also an object whose lists
   (phrases not found, fields not found) are both empty; on 35697365 no element was tested for that reason. With the
   switch, the object is an error only when one of its lists is not empty. An empty object is still a sign that PubMed
   read something in the query in another way than it was written: a term with brackets inside, as in
   (proBNP(1-76)[tiab]), and an unknown field tag are searched in all fields. So the elements whose test query returned
   one, and the object PubMed returns for the final string, are recorded (v9: empty_error_objects, final_string_errors).
--no-reviews (R9-1). After pruning, records that PubMed types as "Review" are left out: NOT (review[pt:noexp]) is added
   to the final string, as its last line. The clause has brackets of its own, so that a second type can be added inside them.
   When the flat layout is not possible, the whole string goes into brackets first. :noexp leaves
   systematic reviews that do not also carry the type "Review", and meta-analyses, in the results. No earlier decision
   is changed. The rule needs the answer of packet_documents.py (--documents): when the packet says that the review will
   include documents other than reports of primary studies (decision "yes"), the clause is not added. A missing answer,
   or one given for another review or another packet text, stops the script before any PubMed call. So does an answer
   marked as made by hand, and one given to another question text than the present one of packet_documents.py;
   --test-answer lets these two pass, for a test of the code, and is then written into the manifest. Recorded: the count
   before and after, the reader test records lost, and the reader records lost. The merge had already removed reviews
   from the reader test set, so the first number is 0 almost by construction and is no evidence for the rule; the
   second one counts every record a reader named, also those the merge set aside.
--near A (R9-2). A term that R6 or the v7 pass would remove, because no reader test record needs it, stays when the
   records that only it brings into the string are at least A times as rich in near records as the string was before
   pruning. A record is near when PubMed lists it among the similar articles of at least two of the reader test records
   that the string finds; the test records themselves do not count. Reason: when the readers found few test records, "no test record needs it" says
   little, and the similar articles say more about what the term brings. --near-limit X: only while the term's stored
   cost is under X of the merged string (0 = no limit); that is its cost when the blocks were first joined, before limits and pruning. Protected terms and terms under the floor are treated as before.
   Not built for r81, with which it is refused. Recorded: the near records of the string, how many test records had no list, every term kept, and which of these the final string
   needs after all, because terms removed later had found the same test record. Records hidden from the agents do not count as near.
--limit-sure L (R9-3). A narrowing limit other than the one on human studies is accepted only when, besides the conditions
   of R1 and R4, we can be 90% sure that it loses less than the share L of the relevant records. The evidence is every
   reader test record that the blocks find, development and validation: the one-sided 90% upper limit (Clopper-Pearson)
   of the share the limit loses must be under L. Reason: R1 and R4 look at the development records only, and a few records
   say little: a limit that lost 2 of 54 of them, and 2 of 16 validation records, cost 20% of the reference reports of a
   training review. With L = 0.1 a limit needs 22 records when it loses none, 38 with one loss, 52 with two. Recorded for
   every limit: all_lost and upper90; a limit refused by this rule alone has by = "R9-3".
Layout (no switch). The final string is written with one part per line, every line with balanced brackets of its own and none
   around the whole. PubMed reads AND and NOT from left to right, so nothing changes in meaning. The flat form is used only
   when it finds the same number of records and the same test records; otherwise the string stays as it was (v9: layout).
The result file is step8_v9.json. It keeps every key of step8_v8.json and adds "v9".

What follows is the text of step8_v8.py, with the usage of this file.

Step 8 builder v8: from the merged reader terms to the final PubMed string (v7 plus the rules R8-1 to R8-5, each behind a switch).

FROZEN 22 December 2026: version 8 is --rules frozen, that is r82,r83,r84,r85 with the default settings. r81 failed its
acceptance criteria on the training reviews and is off; its code stays here so that the tested arms can be rebuilt.

Inputs: a strand run (frame.json, readers.json, merge_v4_diag.json, marginal_v4.json) and the narrowing elements an
agent proposed from the protocol (optional.json). Everything here is code; it uses only the packet, the frame and the
records the readers found, never the review's own search, its included studies or its size. The PubMed date cap (the
review's last search date) is read from the manifests of the elements run and the strand run, where those runs
stored it; the review's extraction files are not opened.

R1 to R7 are v7, unchanged (see step8_v7.py). With no rule switched on, this script makes exactly the decisions of v7.
R8-1 to R8-4 were designed on 25 training reviews of groups 1 to 5, after their v7 strings had been scored and
diagnosed; R8-5 was added after the 26th (32544153) was scored, and was prompted by it. Results on those 26 reviews are
not an unbiased test of any of these rules; only reviews that were held out can test them.

R8-1 Pruning on fresh costs, repeated (size). After the v7 pruning pass, the cost of every unprotected term is measured
   again as the records the current string loses without it; every heading, and every text word whose cost is at least
   the floor, is tested costliest first and removed when the string still finds every reader test record (development
   and validation) it found after the v7 pass. The pass is repeated on fresh costs until one removes nothing; the floor
   is max(1% of N, N/E), with N the records of the current string and E the reader test records it finds (--floor one
   = 1% of N, 2ne = max(1% of N, 2N/E); --evidence dev protects development records only; --evidence-share 0.5 is
   the stress check with the reader test set of this rule cut to half).
R8-2 A text anchor for each concept (recall). A reader who proposed a broader term counts as a supporter of every
   narrower reader term nested in it, and for each concept the text term supported by at least ceil(0.7 n) readers (5
   of 7) that finds the most reader test records is added to the block when the merge did not choose it. The term is
   protected in pruning when all readers support it and it alone finds at least 90% of the test records its block finds.
   Nested means nested by wording (the same words under a shorter truncation, or a phrase that contains the broader
   word or phrase), or that the broader term finds all of the narrower term's reader test records and at least 90% of
   its records (one PubMed count). Among terms that find the same number of test records, a term the merge chose goes
   first, then the term with fewer records. The test records are development and validation records together.
R8-3 One design restriction, and it is tested (recall). When the frame sets a trial design, the fixed trial filter is
   tested: if it loses more than 5% of the development records that the concept blocks find, it is replaced once by the
   completed form (random*[tiab] in place of randomized[tiab] and randomly[tiab]; trial[tiab] in place of trial[ti]).
   While the trial filter is on, no narrowing element of kind "design" is tested or added.
R8-4 Heading cover does not remove a cheap text word (recall). In pruning, a text word that passes the removal test is
   still kept when one of its reader test records would then be found in its concept only through headings, as long as
   its cost is under 5% of the string (--r84-limit). The cost is the stored cost against the narrowed string in the v7
   pass and the fresh cost against the current string in the R8-1 passes; above the limit the word is removed as before.

How the rules are applied where the design left a choice (all logged in step8_v8.json):
- R8-1: the reader test records a string finds are worked out as in v7, from each term's stored test records and one
  PubMed check of the filter and narrowing clauses. Costs within a pass are not re-measured; ties keep block order.
  For a string under 10,000 records each term's record set inside the string is fetched once and costs are set
  arithmetic; the string of every pass that removes a term is checked against a fresh PubMed count, and the pass is
  redone on fresh counts if the two differ. E counts development and validation records, also with --evidence dev.
  R5 and R6 run in the v7 pass only.
- R8-2: a text term is a term with no index tag inside it ([mh], [majr], [pa], [sh], [nm], [pt], [dp], [la]); it must
  find at least one reader test record. The broader term may be any reader term of the concept that PubMed accepted.
  Two wordings that differ only in hyphens, spaces or quotes are one term. An added term is appended to its block
  before narrowing, its cost in the merged string is measured, and the v7 packet rule (R2) can protect it.
  A term that lies by its wording inside a term the merge chose is not added: the string already finds every record
  it finds, and as a second form it could only take the place of the broader form in pruning.
- R8-3: the loss is measured with one PubMed check of the filter on the reader test set, against the development
  records the merged blocks find by their stored test records. The frame's design is read as in v7 (design_filter).
- R8-4: all stored test records of the word count (development and validation), whether or not the string finds
  them. A record counts when no other text word left in the concept finds it and a heading left in the concept does.
  A heading is a term v7 treats as one ([mh], [majr], [pa], [sh]); as in v7, an [nm] term counts as a text word.
- The floor of the v7 pass stays 1% of the stored merged string, also when R8-2 added a term or R8-3 changed the filter.
- --evidence-share S (stress check of R8-1 only): the records R8-1 protects, and E in its floor, are limited to a
  share S of the reader test set, chosen by a hash of each record's PMID. Everything before R8-1 is unchanged.
- The files are written to a hidden folder beside the output folder, which is renamed to its label as the last step.
  A run that failed leaves no folder, an existing folder is never written into, and a folder with the label is complete.

R8-5 (added 22 December 2026, after group 5 was scored; not in the design document). The v7 pruning pass keeps every
   validation record the string finds, as well as every development record. Reason: on a review with four AND-ed
   concept blocks (32544153) the pass kept 63 of 63 development records, lost 3 of the 30 validation records the string
   found (30 of 33 before, 27 of 33 after) and cut the string from 8,697 to 1,044 records; the validation loss was the
   visible sign that pruning had fitted the development records. Development and validation together are the whole
   reader test set, so with r85 the pass loses no reader test record, whatever that record costs, and no reader test
   record is left as a check. The guarantee is on test records, not on terms: another term may be pruned instead.
   With r81 on as well, R8-1 can still drop validation records under --evidence dev or --evidence-share below 1, so
   r85 with r81 and --evidence dev is refused.

What 'val' in the output means: as in v7, R6 uses the validation third of the reader test set. R8-1 (unless
--evidence dev), R8-2 and R8-4 use it too: R8-1 keeps every validation record the string finds after the v7 pass,
R8-2 chooses and protects its term on development and validation records together, and R8-4 keeps a word for either.
R8-5 keeps every validation record in the v7 pass. With any of these four on (so in the frozen version), 'val' is
in-sample and is not a check of the string. Only narrowing, R8-3 and the v7 pruning test without r85 leave the
validation records unused.

Usage: python3 step8_v10.py PMID RUN_LABEL ELEMENTS_LABEL OUT_LABEL [--rules frozen10 | frozen9 | frozen | LIST] [--floor one|ne|2ne]
                           [--r84-limit 0.05] [--evidence devval|dev] [--evidence-share 1.0] [--no-sets]
                           [--fix-errors] [--no-reviews] [--documents LABEL|FILE] [--test-answer] [--near A] [--near-limit X] [--limit-sure L]
  --rules           "frozen9" (version 9: the rules of version 8 with --fix-errors, --no-reviews, --near 0.75 --near-limit 0.03
                    and --limit-sure 0.1), "frozen"
                    (= r82,r83,r84,r85, version 8), or a comma-separated list from r81,r82,r83,r84,r85;
                    default none, which is v7 behaviour. There is no "all".
  --documents       the answer of packet_documents.py: a label under runs/PMID/ (the file LABEL/documents.json is read;
                    default documents_v9) or the path of the file. Read only with --no-reviews.
  --test-answer     for tests of the code only: accept an answer made by hand, or given to another question text
  --evidence-share  share of the reader test set that R8-1 uses (default 1.0; 0.5 for the stress check)
  --no-sets         R8-1 measures every cost by a fresh PubMed count (same decisions; more calls)
This script has no list of training or held-out reviews: it runs on any PMID it is given.
"""
import argparse, ast, hashlib, json, math, os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R, run_strands as S, merge_v4 as M4, similar_articles as SA, spelling as SP

MIN_CUT, MAX_LOSS, MIN_CIT, FLOOR, LONG, MIN_EVID = 0.30, 0.05, 20, 0.01, 6000, 40
HUMANS = " NOT (animals[mh] NOT humans[mh])"
D_OBS = ('("Epidemiologic Studies"[mh] OR "Registries"[mh] OR cohort*[tiab] OR "case control"[tiab] OR "follow up"[tiab] OR '
         '"followed up"[tiab] OR observational[tiab] OR longitudinal[tiab] OR prospective*[tiab] OR retrospective*[tiab] OR '
         '"cross sectional"[tiab] OR registr*[tiab] OR epidemiolog*[tiab])')
HEAD = re.compile(r"\[(mh|majr|pa|sh|mesh)", re.I)
CIT = re.compile(r"(^|[^a-z])(refs?|references?|citing|cited|citations?|similar|related|bibliograph\w*)([^a-z]|$)")
STOP = {"or", "and", "of", "the", "any", "in", "with", "a", "an", "to", "for"}
# v8
RULES = ("r81", "r82", "r83", "r84", "r85")
FROZEN = ("r82", "r83", "r84", "r85")   # version 8; version 9 (frozen9) = these rules, --fix-errors, --no-reviews, --near NEAR and --limit-sure SURE
NEAR, NEAR_LIMIT, NEAR_LISTS = 0.75, 0.03, 2   # R9-2: share of the string's density, cost limit (0 = none), and in how many lists a near record must stand
NO_REVIEWS = "NOT (review[pt:noexp])"   # R9-1; in brackets, so that a second type can be added inside them

SURE, CONF = 0.1, 0.90   # R9-3: the largest share of relevant records a limit may lose, and how sure we must be of it

def upper(x, n, conf=CONF):
    """One-sided upper limit (Clopper-Pearson) of a share, x of n seen."""
    if n == 0 or x >= n: return 1.0
    lo, hi = x / n, 1.0
    for _ in range(60):
        p = (lo + hi) / 2; below = sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(x + 1))
        if below > 1 - conf: lo = p
        else: hi = p
    return hi

def flat(q):
    """The same search, one part per line and every part balanced on its own; None when the string is not a plain row of
    bracketed parts joined by AND and NOT. PubMed reads AND and NOT from left to right, so no outer brackets are needed.
    The brackets around a single term go, except where the term itself holds an operator or a bracket: PubMed would read
    proBNP(1-76)[tiab] as two words joined by AND, and without its brackets that AND would act on the whole line."""
    def split(s, ops):
        out, buf, d, inq, op, i = [], "", 0, False, "", 0
        while i < len(s):
            ch = s[i]
            if ch == '"': inq = not inq
            elif not inq and ch in "()": d += 1 if ch == "(" else -1
            m = re.match(r"\s+(AND|OR|NOT)\s+", s[i:]) if not inq and d == 0 and ch.isspace() else None
            if m: out.append((op, buf.strip())); op, buf, i = m.group(1), "", i + len(m.group(0)); continue
            buf += ch; i += 1
        out.append((op, buf.strip()))
        return out if d == 0 and not inq and all(o in ops for o, _ in out[1:]) else None
    def whole(t):   # is the text one bracket pair from its first to its last character?
        d, inq = 0, False
        for i, ch in enumerate(t):
            if ch == '"': inq = not inq
            elif not inq and ch in "()":
                d += 1 if ch == "(" else -1
                if d == 0: return i == len(t) - 1
        return False
    parts = split(" ".join(q.split()), ("AND", "NOT")); lines = []
    if not parts or not all(t.startswith("(") and whole(t) for _, t in parts): return None
    for op, t in parts:
        terms = split(t[1:-1], ("OR",))
        if terms:
            bare = [x[1:-1].strip() if x.startswith("(") and whole(x) and "(" not in x[1:-1] and len(split(x[1:-1], ("AND", "OR", "NOT")) or [0, 0]) == 1 else x for _, x in terms]
            t = "(" + " OR ".join(bare) + ")"
        lines.append(f"{op} {t}".strip())
    return "\n".join(lines)
CORE_SHARE, NEST_SHARE, PROT_SHARE, SET_LIMIT = 0.7, 0.9, 0.9, 10000
INDEXED = re.compile(r"\[(mh|majr|pa|sh|mesh|nm|pt|dp|la)", re.I)   # R8-2: a text term has none of these inside it
RCT_COMPLETED = ("(randomized controlled trial[pt] OR controlled clinical trial[pt] OR random*[tiab] OR placebo[tiab] OR "
                 "clinical trials as topic[mesh:noexp] OR trial[tiab]) NOT (animals[mh] NOT humans[mh])")
assert RCT_COMPLETED == S.COCHRANE_RCT.replace("randomized[tiab]", "random*[tiab]").replace(" OR randomly[tiab]", "").replace("trial[ti]", "trial[tiab]")
FIELD_COVERS = {"tw": {"tw", "tiab", "ti"}, "tiab": {"tiab", "ti"}, "ti": {"ti"}}
DEPENDS = ("run_stirl4.py", "run_strands.py", "merge_v4.py", "eutils.py", "similar_articles.py", "spelling.py")   # the modules this script decides with; hashed into the manifest

def stems(s): return {w[:6] for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP}
def heading(t):
    m = re.fullmatch(r'"?([^"\[]+)"?\[(mh|majr|pa)(:noexp)?\]', t, re.I); return m.group(1) if m else None

def in_packet(t, txt, words):
    if HEAD.search(t) or " AND " in t or " OR " in t: return False
    b = re.sub(r"\[[^\]]+\]$", "", t).strip().strip('"').lower()
    if not b: return False
    if " " in b or "-" in b:
        return re.search(r"\b" + r"[\s\-]".join(map(re.escape, re.split(r"[\s\-]+", b.rstrip("*")))) + (r"\w*" if b.endswith("*") else r"\b"), txt) is not None
    if b.endswith("*"): return len(b) >= 5 and any(w.startswith(b[:-1]) for w in words)
    return b in words

def nk(t): return t.replace('"', "").lower().strip()

def citation_records(readers):
    out = set()
    for r in readers:
        for t in (r.get("test_set") or []) if isinstance(r, dict) else []:
            if not isinstance(t, dict): continue
            k = str(t.get("route_type", "")).lower()
            if k == "citation" or (k not in ("citation", "search") and CIT.search(str(t.get("route", "")).lower().replace("_", " "))): out.add(str(t.get("pmid", "")).strip())
    return out

class PM(S.PM):
    """S.PM with a count of the PubMed requests made, by phase of the builder (a retried request counts once)."""
    def __init__(self, cap, block): super().__init__(cap, block); self.calls, self.phase = {}, "narrowing"
    def es(self, term, retmax=0):
        self.calls[self.phase] = self.calls.get(self.phase, 0) + 1; return super().es(term, retmax)

# R8-2: nesting by wording
def lex(t):
    """One text word or phrase as (words, truncated, field); None for a composite or indexed term."""
    m = re.fullmatch(r'"?([^"\[\]()]+?)"?\[(tiab|ti|tw)\]', t.strip(), re.I)
    if not m or re.search(r"\b(AND|OR|NOT)\b", m.group(1)): return None
    b = re.sub(r"[\s\-]+", " ", m.group(1).lower()).strip(); w = b.rstrip("*").strip().split()
    return (tuple(w), b.endswith("*"), m.group(2).lower()) if w and not any("*" in x for x in w) else None

def lex_broader(y, x):
    """True when y finds by its wording everything x finds: the same words under a shorter truncation, or x is a
    phrase that contains the word or phrase y (in a field y covers)."""
    if y is None or x is None: return False
    (yw, ystar, yf), (xw, xstar, xf) = y, x
    if xf not in FIELD_COVERS[yf]: return False
    n = len(yw)
    for i in range(len(xw) - n + 1):
        if xw[i:i + n - 1] != yw[:n - 1]: continue
        w, cut = xw[i + n - 1], xstar and i + n == len(xw)   # cut: this word of x is itself truncated
        if (w.startswith(yw[-1]) if ystar else (w == yw[-1] and not cut)): return True
    return False

# R11-1 (--protect-share): which protected terms are tested for removal
def same_word(a, b):
    """The same word or phrase under another truncation (influenza and influenza*, vaccin* and vaccination); the field is not compared."""
    x, y = lex(a), lex(b)
    if not x or not y or len(x[0]) != len(y[0]) or x[0][:-1] != y[0][:-1]: return False
    p, q = x[0][-1], y[0][-1]
    return p == q or (x[1] and q.startswith(p)) or (y[1] and p.startswith(q))

def never_tested(anchors, anchors8, blocks):
    """R11-1: the terms that are never tested for removal, as {(concept, term): reason}. For each concept the heading that
    matches its name best: R2 protects one heading for every alternative in the name, and of these the best match stays
    fixed, the first alternative among equals. And the main word of the concept as R8-2 works it out, whether or not it
    meets the protection bar, with every text term of its block that is the same word under another truncation, and the
    broader chosen term that holds a main word which was not added for that reason. A term
    is fixed in its own concept only. A term that is protected only as a word of the packet is not here."""
    out = {}
    for c, lst in anchors.items():
        z = [(y[2], -i, y[1]) for i, y in enumerate(lst) if y[1]]
        if z: out[(c, max(z)[2])] = "main heading"
    for x in anchors8:
        if not x.get("term"): continue
        out[(x["concept"], x["term"])] = "main word"
        if x.get("inside_chosen_term"): out.setdefault((x["concept"], x["inside_chosen_term"]), "main word inside a broader word")   # the main word was not added because this broader chosen term holds it: without it the main word would stand in no form
        for t in blocks.get(x["concept"], []):
            if same_word(t, x["term"]): out.setdefault((x["concept"], t), "main word in another truncation")
    return out

def pays(c, t, k, total, share, fixed):
    """R11-1: is this protected term of concept c tested for removal? Yes when the rule is on, the term is not one of those
    that are never tested in this concept, and it brought at least the share of the joined records (k of total)."""
    return bool(share) and (c, t) not in fixed and k >= share * total

def text_anchors(frame, m, readers, pm):
    """R8-2: for each concept, the text term with pooled support of at least ceil(0.7 n) readers that finds the most
    reader test records, with the readers who support it and whether it meets the protection bar."""
    ids = [c["id"] for c in frame["concepts"]]; N = len(readers); core = math.ceil(CORE_SHARE * N); out = []
    parsed = [M4.reader_terms(r, frame, lambda s: None, i + 1)[0] for i, r in enumerate(readers)]
    for c in ids:
        who = {}
        for ri, bl in enumerate(parsed):
            for t in bl.get(c, []): who.setdefault(M4.key(t), set()).add(ri)
        rows = [x for x in m["stats"][c]["terms"] if "dropped" not in x]
        H = {x["term"]: set(x.get("dev", [])) | set(x.get("val", [])) for x in rows}
        L = {x["term"]: lex(x["term"]) for x in rows}; W = {x["term"]: who.get(M4.key(x["term"]), set()) for x in rows}
        def pooled(x, target, st):
            t = x["term"]; sup = st["sup"]
            if not st["started"]:
                st["started"] = True; sup |= W[t]
                for y in rows:
                    if y is not x and lex_broader(L[y["term"]], L[t]) and W[y["term"]]:
                        sup |= W[y["term"]]; st["via"].append([y["term"], "wording"])
            while len(sup) < target:
                pool = [y for y in rows if y is not x and y["term"] not in st["tried"] and W[y["term"]] - sup
                        and H[y["term"]] >= H[t] and y["records"] >= NEST_SHARE * x["records"]]
                if len(sup | set().union(*[W[y["term"]] for y in pool])) < target: break   # the target cannot be reached
                y = max(pool, key=lambda y: (len(W[y["term"]] - sup), -y["records"])); st["tried"].add(y["term"])
                n = pm.count(f"({t}) AND ({y['term']})"); st["counts"] += 1
                if n >= NEST_SHARE * x["records"]: sup |= W[y["term"]]; st["via"].append([y["term"], f"finds {n} of its {x['records']} records"])
            return len(sup)
        best, counts = None, 0   # most test records first; among equals a term the merge chose, then fewer records
        for x in sorted([x for x in rows if not INDEXED.search(x["term"]) and H[x["term"]]], key=lambda x: (-len(H[x["term"]]), not x.get("chosen"), x["records"])):
            st = {"sup": set(), "via": [], "tried": set(), "counts": 0, "started": False}; ok = pooled(x, core, st) >= core; counts += st["counts"]
            if ok: best = (x, st); break
        if not best:
            out.append({"concept": c, "term": None, "note": f"no text term with the support of {core} of {N} readers finds a reader test record", "pubmed_counts": counts}); continue
        x, st = best; t = x["term"]
        # a term inside a merge-chosen term by wording is not added: the string already finds all its records
        inside = None if x.get("chosen") else next((y["term"] for y in rows if y.get("chosen") and lex_broader(L[y["term"]], L[t])), None)
        block = set().union(*[H[y["term"]] for y in rows if y.get("chosen")]) | H[t]
        alone = len(H[t]) >= PROT_SHARE * len(block); before = st["counts"]
        unanimous = not inside and alone and pooled(x, N, st) == N; counts += st["counts"] - before
        out.append({"concept": c, "term": t, "votes": x["votes"], "support": len(st["sup"]), "readers": N, "needed": core,
                    "pooled_from": st["via"], "test_records": len(H[t]), "block_test_records": len(block), "records": x["records"],
                    "chosen_by_merge": bool(x.get("chosen")), "added": not x.get("chosen") and not inside, "inside_chosen_term": inside,
                    "meets_protection_bar": bool(unanimous),
                    "pubmed_counts": counts})
    return out

def stored_cap(pmid, run, el_label):
    """The PubMed date cap the stored counts were measured under: 'pubmed_cap' in the manifest of the elements run and
    of the strand run. The review's extraction files (which R.cap_date reads) are not opened."""
    caps = {}
    for l in (el_label, run):
        f = f"{R.EV}/runs/{pmid}/{l}/manifest.json"
        c = json.load(open(f)).get("pubmed_cap") if os.path.exists(f) else None
        if c: caps[l] = c
    if not caps: sys.exit(f"no pubmed_cap in the manifest of runs/{pmid}/{el_label} or runs/{pmid}/{run}; the builder does not read the cap from anywhere else")
    if len(set(caps.values())) > 1: sys.exit(f"the elements run and the strand run were capped at different dates ({caps}); the stored counts are not comparable")
    cap = next(iter(caps.values()))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cap): sys.exit(f"pubmed_cap {cap!r} is not a date")
    return cap, caps

def pubmed_error(e):
    """--fix-errors: PubMed's error object is an error only when one of its lists is not empty."""
    return any(e.values()) if isinstance(e, dict) else bool(e)

def question_sha():
    """sha256 of QUESTION as it stands in packet_documents.py; read from the text of the file, so that nothing of it runs here."""
    f = f"{os.path.dirname(os.path.abspath(__file__))}/packet_documents.py"
    for x in ast.parse(open(f).read()).body:
        if isinstance(x, ast.Assign) and [getattr(t, "id", None) for t in x.targets] == ["QUESTION"]: return hashlib.sha256(ast.literal_eval(x.value).encode()).hexdigest()
    sys.exit(f"{f} holds no QUESTION; the answer cannot be checked against it")

def documents_answer(pmid, name, test=False):
    """R9-1: the answer of packet_documents.py for this review, this packet text and the present question; anything else
    stops the script. test (--test-answer) lets a hand-made answer and an answer to another question text pass."""
    f = name if "/" in name or name.endswith(".json") else f"{R.EV}/runs/{pmid}/{name}/documents.json"
    if not os.path.exists(f): sys.exit(f"--no-reviews needs the answer of packet_documents.py, and {f} does not exist; run packet_documents.py {pmid} first")
    d = json.load(open(f))
    if d.get("pmid") != pmid: sys.exit(f"{f} is the answer for {d.get('pmid')}, not for {pmid}")
    if d.get("packet_sha256") != hashlib.sha256(R.packet_text(pmid)[0].encode()).hexdigest(): sys.exit(f"{f} was given for another packet text than the one this run uses")
    if d.get("decision") not in ("yes", "no"): sys.exit(f"{f} holds no decision (yes or no)")
    if d.get("hand_made") and not test: sys.exit(f"{f} is marked as made by hand; it is no answer to the packet question (--test-answer accepts it for a test of the code)")
    if d.get("question_sha256") != question_sha() and not test: sys.exit(f"{f} answers another question text than the present one of packet_documents.py (--test-answer accepts it for a test of the code)")
    return f, d

def main():
    ap = argparse.ArgumentParser(description="Step 8 builder v10: version 9 plus --spelling and --covered; version 10 is --rules frozen10.")
    ap.add_argument("pmid"); ap.add_argument("run"); ap.add_argument("elements"); ap.add_argument("out")
    ap.add_argument("--rules", default=""); ap.add_argument("--floor", default="ne", choices=["one", "ne", "2ne"])
    ap.add_argument("--r84-limit", type=float, default=0.05); ap.add_argument("--evidence", default="devval", choices=["devval", "dev"])
    ap.add_argument("--evidence-share", type=float, default=1.0); ap.add_argument("--no-sets", action="store_true")
    ap.add_argument("--fix-errors", action="store_true"); ap.add_argument("--no-reviews", action="store_true"); ap.add_argument("--documents", default="documents_v9")
    ap.add_argument("--test-answer", action="store_true", help="for tests of the code only")
    ap.add_argument("--near", type=float, default=0.0); ap.add_argument("--near-limit", type=float, default=0.0)
    ap.add_argument("--limit-sure", type=float, default=0.0)
    ap.add_argument("--spelling", action="store_true"); ap.add_argument("--covered", action="store_true")
    ap.add_argument("--protect-share", type=float, default=0.0, help="R11-1: a protected term that brought at least this share of the joined records is tested for removal (0 = off)")
    ap.add_argument("--cit-all", action="store_true", help="R11-3: a limit that loses no test record may meet the minimum of citation-found records over all test records")
    ap.add_argument("--shared", action="store_true", help="R11-4: a term that satisfies two AND-ed concept blocks is changed in the smallest way when the change passes the limit test")
    a = ap.parse_args(); pmid, run, el_label, label = a.pmid, a.run, a.elements, a.out
    if not 0 < a.evidence_share <= 1: sys.exit("--evidence-share must be above 0 and at most 1")
    rules = sorted({r.strip().lower() for r in a.rules.split(",") if r.strip()})
    if rules == ["frozen10"]: rules, a.spelling, a.covered = ["frozen9"], True, True   # version 10
    if rules == ["frozen9"]: rules, a.fix_errors, a.no_reviews, a.near, a.near_limit, a.limit_sure = ["frozen"], True, True, NEAR, NEAR_LIMIT, SURE   # version 9
    if not 0 <= a.limit_sure < 1: sys.exit("--limit-sure must be from 0 (off) to under 1")
    if a.near < 0 or not 0 <= a.near_limit <= 1: sys.exit("--near must be 0 (off) or more, --near-limit from 0 (none) to 1")
    rules = list(FROZEN) if rules == ["frozen"] else [] if rules == ["none"] else rules
    if [r for r in rules if r not in RULES]: sys.exit(f"unknown --rules {a.rules!r}: use frozen10, frozen9, frozen or none alone, or a list from {', '.join(RULES)}")
    r81, r82, r83, r84, r85 = (r in rules for r in RULES)
    if r81 and a.near: sys.exit("--near is not built for r81: R8-1 would remove the kept terms again")
    if r81 and r85 and a.evidence == "dev": sys.exit("r85 with r81 and --evidence dev is refused: R8-1 would drop the validation records R8-5 keeps")
    if a.protect_share and not FLOOR <= a.protect_share <= 1: sys.exit("--protect-share must be 0 (off) or from 0.01, the floor of the v7 pass, to 1")
    if (a.cit_all or a.shared) and not (a.protect_share and a.limit_sure): sys.exit("--cit-all and --shared are rules of version 11 with --protect-share and --limit-sure: they are refused without them")
    if a.protect_share and not (r82 and r84 and r85): sys.exit("--protect-share is refused without r82, r84 and r85: the main word of R8-2, the test of R8-4 and the keeping of every test record (R8-5) are part of the rule")
    d = f"{R.EV}/runs/{pmid}/{run}"; root = f"{R.EV}/runs/{pmid}/{label}"
    if os.path.exists(root): sys.exit(f"{root} already exists; an existing folder is not overwritten")
    docs_f, docs = documents_answer(pmid, a.documents, a.test_answer) if a.no_reviews else (None, None)   # R9-1: read before any PubMed call
    J = lambda f: json.load(open(f"{d}/{f}"))
    frame, m, mg = J("frame.json"), J("merge_v4_diag.json"), J("marginal_v4.json"); ids = [c["id"] for c in frame["concepts"]]
    readers = J("readers.json"); cit = citation_records(readers)
    els = json.load(open(f"{R.EV}/runs/{pmid}/{el_label}/optional.json"))["elements"]
    cap, caps = stored_cap(pmid, run, el_label)
    pm = PM(cap.replace("-", "/"), {pmid}); log = lambda s: print(f"[{R.now()}] {pmid} {s}", flush=True)
    log(f"step 8 builder v10, rules {rules or 'none (v7)'}, fix-errors {'on' if a.fix_errors else 'off'}, no-reviews {'on' if a.no_reviews else 'off'}, near {(f'{a.near:g}' + (f' under {a.near_limit:g}' if a.near_limit else '')) if a.near else 'off'}, limit-sure {f'{a.limit_sure:g}' if a.limit_sure else 'off'}, spelling {'on' if a.spelling else 'off'}, covered {'on' if a.covered else 'off'}, floor {a.floor}, R8-4 limit {a.r84_limit}, evidence {a.evidence}"
        + (f" (share {a.evidence_share})" if a.evidence_share < 1 else "") + (f", protect-share {a.protect_share:g}" if a.protect_share else "") + f", PubMed cap {cap}")
    design = f" AND {S.COCHRANE_RCT}" if m.get("design_filter") else ""
    chosen = {c: [x["term"] for x in m["stats"][c]["terms"] if x.get("chosen")] for c in ids}
    hitsof = {c: {x["term"]: set(x.get("dev", [])) | set(x.get("val", [])) for x in m["stats"][c]["terms"]} for c in ids}
    string = lambda cur, sfx: " AND ".join("(" + " OR ".join(f"({t})" for t in cur[c]) + ")" for c in ids) + design + sfx
    T = m["pooled_test_set"]; dev, val = set(m["development"]), set(m["validation"])
    # R8-2: a text anchor for each concept, added to its block when the merge did not choose it
    anchors8, added = [], {}
    if r82:
        pm.phase = "R8-2 anchors"; anchors8 = text_anchors(frame, m, readers, pm)
        for x in anchors8:
            if x["term"] and x["added"]: chosen[x["concept"]].append(x["term"]); added.setdefault(x["concept"], set()).add(x["term"])
            log(f"R8-2 {x['concept']}: " + (f"{x['term']} ({x['support']} of {x['readers']} readers, {x['test_records']}/{x['block_test_records']} test records, "
                f"{x['records']} records) {'ADDED' if x['added'] else 'already chosen' if x['chosen_by_merge'] else 'not added: inside the chosen term ' + x['inside_chosen_term']}"
                f"{', meets the protection bar' if x['meets_protection_bar'] else ''}" if x["term"] else x["note"]))
    # R8-3: the fixed trial filter is tested; replaced once by the completed form when it loses too much
    r83_log = None
    if r83 and design:
        pm.phase = "R8-3 filter"; cd = set(dev)
        for c in ids: cd &= set().union(*[hitsof[c][t] for t in chosen[c]])
        lost = cd - pm.hits(S.COCHRANE_RCT, T); swap = len(lost) > MAX_LOSS * len(cd)
        r83_log = {"dev_found_by_concept_blocks": len(cd), "dev_lost_by_fixed_filter": len(lost), "loss": round(len(lost) / len(cd), 3) if cd else 0,
                   "limit": MAX_LOSS, "form_used": "completed" if swap else "fixed", "filter": RCT_COMPLETED if swap else S.COCHRANE_RCT, "design_elements_not_tested": []}
        if swap: design = f" AND {RCT_COMPLETED}"
        log(f"R8-3: the trial filter loses {len(lost)}/{len(cd)} development records the concept blocks find -> {r83_log['form_used']} form")
    elif r83: r83_log = {"note": "the frame sets no trial design; the rule does not apply"}
    # R1 and R4: narrowing
    pm.phase = "narrowing"
    n0 = pm.count(string(chosen, "")); all0 = pm.hits(string(chosen, ""), T); d0 = all0 & dev; c0 = d0 & cit
    ca0 = all0 & cit   # R11-3: the citation-found records among all test records the joined blocks find
    if r83 and design: r83_log["dev_lost_by_form_used"] = len(cd - d0)
    empty9 = []   # --fix-errors: elements whose test query returned an error object with empty lists
    def trial(sfx, e, nq):
        s2 = sfx + (HUMANS if e["kind"] == "humans" else f" AND {e['block']}"); q = string(chosen, s2)
        el = pm.es(q).get("errorlist")
        if a.fix_errors and el and not pubmed_error(el) and e["id"] not in empty9: empty9.append(e["id"])
        if (pubmed_error(el) if a.fix_errors else el): return None
        n = pm.count(q); h = pm.hits(q, T); cut = 1 - n / nq if nq else 0; lost, cl = len(d0 - h), len(c0 - h)
        ok = cut >= MIN_CUT and lost <= MAX_LOSS * len(d0) and (e["kind"] == "humans" or (len(c0) >= MIN_CIT and cl <= max(1, int(MAX_LOSS * len(c0)))))
        via = bool(a.cit_all) and e["kind"] != "humans" and not ok and cut >= MIN_CUT and len(ca0) >= MIN_CIT and not all0 - h   # R11-3: no test record lost, and enough citation-found records among all of them
        ok = ok or via
        rec = {"id": e["id"], "kind": e["kind"], "cut": round(cut, 3), "dev_lost": f"{lost}/{len(d0)}", "citation_dev_lost": f"{cl}/{len(c0)}"}
        if a.cit_all and e["kind"] != "humans": rec["citation_all_lost"] = f"{len(ca0 - h)}/{len(ca0)}"
        if a.limit_sure and e["kind"] != "humans":   # R9-3: all test records, with the uncertainty of their number
            gone = len(all0 - h); top = upper(gone, len(all0)); rec.update(all_lost=f"{gone}/{len(all0)}", upper90=round(top, 4))
            if ok and top >= a.limit_sure: ok = False; rec["by"] = "R9-3"
        if via and ok: rec["by"] = "R11-3"
        if e["kind"] == "humans" and not ok and hq is not None:   # R7: no loss among the development records the string still finds
            now = len(hq - h); rec["dev_lost_now"] = f"{now}/{len(hq)}"; ok = bool(hq) and now == 0; rec["by"] = "R7" if ok else None
        rec["added"] = ok
        return s2, n, ok, rec, h & dev
    sfx, nq, decisions, kinds, hq = "", n0, [], set(), None
    order = []
    for e in els:
        if not (e.get("block") or e.get("kind") == "humans"): continue
        if r83 and design and e.get("kind") == "design":   # R8-3: the trial filter is the one design restriction
            decisions.append({"id": e["id"], "kind": "design", "added": False, "note": "not tested: the trial filter is on (R8-3)"})
            r83_log["design_elements_not_tested"].append(e["id"]); log(f"R8-3: design element {e['id']} not tested"); continue
        if a.protect_share and e.get("kind") != "humans" and re.match(r"[\s(]*NOT\b", str(e.get("block") or ""), re.I):
            # R11-2 (version 11 only): a limit that leaves records out by a label ("NOT ...") is joined with AND, and PubMed reads "AND NOT x" as "AND x":
            # the test would be of the opposite limit (it "loses" every test record). It is not tested and not added, and the report says so.
            decisions.append({"id": e["id"], "kind": e["kind"], "added": False, "note": "not tested: its words begin with NOT, and the test joins a limit to the search with AND, which PubMed does not read as leaving records out, so it would measure the opposite limit"})
            log(f"R11-2: element {e['id']} begins with NOT; not tested"); continue
        t = trial("", e, n0)
        if t: order.append((t[1], e))
        else: decisions.append({"id": e["id"], "kind": e["kind"], "added": False, "error": "PubMed error"})
    seq = [e for _, e in sorted(order, key=lambda z: z[0])] + [{"id": "OBS", "kind": "design", "block": D_OBS}]
    hq = set(d0)
    for e in seq:
        if e["id"] == "OBS" and (design or "design" in kinds): continue
        if e["kind"] == "humans" and HUMANS.strip() in (design + sfx):
            decisions.append({"id": e["id"], "kind": "humans", "added": False, "note": "already in the string"}); continue
        t = trial(sfx, e, nq)
        if not t: continue
        decisions.append(t[3]); log(f"narrowing {t[3]}")
        if t[2]: sfx, nq, hq = t[0], t[1], t[4]; kinds.add(e["kind"])
    # R2: protected terms
    f = json.load(open(f"{R.EV}/data/extraction/{pmid}/input_packet.json"))["fields"]
    txt = " ".join(f.get(k, "") or "" for k in ("Review title", "Review objectives", "Review question")).lower(); words = set(re.findall(r"[a-z][a-z\-]+", txt))
    prot, anchors = set(), {}
    for c in frame["concepts"]:
        ch = [x for x in m["stats"][c["id"]]["terms"] if x.get("chosen") or x["term"] in added.get(c["id"], ())]
        for alt in [a_ for a_ in re.split(r"\s+or\s+|/", c["name"]) if stems(a_)]:
            z = [(round(len(stems(heading(x["term"])) & stems(alt)) / len(stems(heading(x["term"])) | stems(alt)), 3), x["votes"], -x["records"], x["term"])
                 for x in ch if heading(x["term"])]
            z = [y for y in z if y[0] > 0]
            if z: prot.add(max(z)[3]); anchors.setdefault(c["id"], []).append([alt, max(z)[3], max(z)[0]])
            else: anchors.setdefault(c["id"], []).append([alt, None, 0])
        prot |= {x["term"] for x in ch if in_packet(x["term"], txt, words)}
    for x in anchors8:   # R8-2: protection of the text anchor (all readers, 90% of the block's test records)
        if not x["term"]: continue
        x["protected_by"] = "R2 (packet word)" if x["term"] in prot else "R8-2" if x["meets_protection_bar"] else None
        if x["meets_protection_bar"]: prot.add(x["term"])
    fixed11 = never_tested(anchors, anchors8, chosen) if a.protect_share else {}   # R11-1: {(concept, term): why it is never tested}
    # R5: one form per term, with the survivor's true marginal cost in the merged string
    pm.phase = "R5 forms"
    recs = {c: {x["term"]: x.get("records") for x in m["stats"][c]["terms"]} for c in ids}
    cost = {(r["concept"], r["term"]): r["delta_records"] for r in mg["terms"]}
    base = [(r["concept"], r["term"]) for r in mg["terms"]]
    merged, pairs = {c: list(v) for c, v in chosen.items()}, []
    for c in ids:
        g = {}
        for t in chosen[c]: g.setdefault(nk(t), []).append(t)
        for v in g.values():
            if len(v) < 2: continue
            rep = next((t for t in v if t in prot), v[0])
            eq = [t for t in v if hitsof[c][t] == hitsof[c][rep] and recs[c][t] == recs[c][rep]]
            if len(eq) < 2: continue
            merged[c] = [t for t in merged[c] if t not in eq or t == rep]; pairs.append([c, rep, [t for t in eq if t != rep], None])
    for p in pairs:
        c, t = p[0], p[1]
        if (t in prot and not (a.protect_share and (c, t) not in fixed11)) or len(merged[c]) == 1: continue   # R11-1: with the rule on, a protected term that is not fixed is measured too
        tr = dict(merged); tr[c] = [y for y in merged[c] if y != t]; cost[(c, t)] = p[3] = max(0, n0 - pm.count(string(tr, "")))
    again11 = [[p[0], p[1], next((r["delta_records"] for r in mg["terms"] if (r["concept"], r["term"]) == (p[0], p[1])), None), p[3]] for p in pairs if p[1] in prot and p[3] is not None]   # R11-1: [concept, term, stored cost, cost measured now]; empty with the rule off
    pm.phase = "R8-2 anchors"
    for x in anchors8:   # R8-2: an added term has no stored cost; measure it in the merged string
        c, t = x["concept"], x["term"]
        if not t: continue
        if x["added"] and t not in merged[c]: x["merged_with"] = next(p[1] for p in pairs if p[0] == c and t in p[2])
        elif x["added"] and (c, t) not in cost and len(merged[c]) > 1:
            tr = dict(merged); tr[c] = [y for y in merged[c] if y != t]; cost[(c, t)] = max(0, n0 - pm.count(string(tr, "")))
        x["cost_in_merged_string"] = cost.get((c, t))
    seen = set(base)
    for c in ids:
        for t in merged[c]:
            cost.setdefault((c, t), 0)
            if (c, t) not in seen: base.append((c, t)); seen.add((c, t))
    order = sorted([z for z in base if z[1] in merged[z[0]]], key=lambda z: -cost[z])   # stable: ties keep the stored order
    log(f"R5: {len(pairs)} duplicate forms merged" + ("; R11-1: cost measured again for " + ", ".join(f"{z[1]} ({z[2]} -> {z[3]})" for z in again11) if again11 else ""))
    # R2 + R3 + R6: pruning on stored per-term hits (OR and AND of blocks are set operations on the test records)
    pm.phase = "v7 pruning pass"
    S_ = pm.hits(f"all[sb]{design}{sfx}", T) if (design or sfx) else set(T)
    def ev(cur):
        s = set(S_)
        for c in ids: s &= set().union(*[hitsof[c][t] for t in cur[c]])
        return s
    def only_headings(c, t, tr):
        """R8-4: the reader test records of text word t that, without t, only headings would find in concept c."""
        U = lambda ts: set().union(*[hitsof[c][y] for y in ts])
        return (hitsof[c][t] - U([y for y in tr[c] if not HEAD.search(y)])) & U([y for y in tr[c] if HEAD.search(y)])
    # R9-2: near records, that is records PubMed lists among the similar articles of at least NEAR_LISTS test records
    kept92, near92, st92 = [], None, {}
    def near_in(cu, D):   # the near records of D that a string finds
        D, q, out = sorted(D), string(cu, sfx), set()
        for i in range(0, len(D), 300): out |= pm.hits(q, D[i:i + 300])
        return out
    if a.near:
        pm.phase = "R9-2 near records"; seen92 = {}
        start = {c: list(v) for c, v in merged.items()}; known = sorted(ev(start))   # the test records the string finds before pruning
        lists92 = SA.similar(known); hidden = {x for x in os.environ.get("STIRL4_EXTRA_BLOCK", "").split(",") if x}   # run_full.py --block-pmid
        for l in lists92.values():
            for x in set(l): seen92[x] = seen92.get(x, 0) + 1
        D0 = near_in(start, {x for x, k in seen92.items() if k >= NEAR_LISTS} - set(T) - {pmid} - hidden)
        n_start = pm.count(string(start, sfx)); st92 = {"n": n_start, "D": D0}
        near92 = {"share": a.near, "limit": a.near_limit, "lists_needed": NEAR_LISTS, "test_records_used": len(known), "near_records_in_the_string": len(D0), "records": n_start, "density": len(D0) / n_start if n_start else 0,
                  "test_records_without_a_list": sorted(x for x in known if not lists92.get(x)), "near_pmids": sorted(D0, key=int)}
        if known and len(near92["test_records_without_a_list"]) == len(known): log("R9-2: PubMed gave no similar articles for any test record; no term can be kept by this rule")
        log(f"R9-2: {len(D0)} near records among {n_start}")
        pm.phase = "v7 pruning pass"
    def alone(c, t, cu):
        """(how many records only this term brings into the string, the near records among them). One query, unless there are more than PubMed lists at once."""
        rest = [y for y in cu[c] if y != t]
        r = pm.es(string({**cu, c: [t]}, sfx) + (f" NOT ({' OR '.join(f'({y})' for y in rest)})" if rest else ""), 9999); u = int(r["count"])
        return u, st92["D"] & set(r.get("idlist") or []) if u <= 9999 else st92["D"] - near_in({**cu, c: rest}, st92["D"])
    def resembles(c, t, cu, why):
        """R9-2: do the records that only this term brings into the string hold near records at least a.near times as often as the string did before pruning?
        When not, the figures are kept for gone(): the term is removed next, or stays under R8-4."""
        st92["next"] = None
        if not a.near or not st92["D"] or t in prot or (a.near_limit and cost[(c, t)] >= a.near_limit * mg["total"]): return False   # R11-1: a protected term that is tested is not held here
        u, m = alone(c, t, cu)
        if u > 0 and m and len(m) / u >= a.near * near92["density"]:
            kept92.append([c, t, u, len(m), round(len(m) / u / near92["density"], 2), why]); return True
        st92["next"] = (u, m); return False
    def gone(c, t, cu):
        """R9-2: this term leaves the string cu; take its own records off the count and the near records."""
        if not a.near or not st92["D"]: return
        u, m = st92["next"] or alone(c, t, cu); st92["n"], st92["D"], st92["next"] = st92["n"] - u, st92["D"] - m, None
    events = []   # every removal and every R8-4 keep, in order
    floor = FLOOR * mg["total"]; cur = {c: list(v) for c, v in merged.items()}
    evid = ev(cur); r6 = len(evid) >= MIN_EVID; noev = []; held = 0; held_terms = []
    if r6:   # R6: no free ride for a floor-exempt word that found no reader test record
        for c in ids:
            for t in list(cur[c]):
                if t in prot or HEAD.search(t) or cost[(c, t)] >= floor or len(cur[c]) == 1: continue
                if not hitsof[c][t] and not resembles(c, t, cur, "finds no test record"): gone(c, t, cur); cur[c].remove(t); noev.append([c, t])
    keep = ev(cur) & ((dev | val) if r85 else dev)   # R8-5: the v7 pass also keeps the validation records
    own11 = []   # R11-1: the protected terms that are tested, each with its cost
    for c, t in order:
        if t not in cur[c] or len(cur[c]) == 1 or (t in prot and not pays(c, t, cost[(c, t)], mg["total"], a.protect_share, fixed11)): continue
        if not HEAD.search(t) and cost[(c, t)] < floor:
            if [c, t] not in [k[:2] for k in kept92]: held += 1; held_terms.append([c, t])
            continue
        tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]
        if t in prot: own11.append([c, t, cost[(c, t)]])
        if keep <= ev(tr):
            if resembles(c, t, cur, "no test record needs it"): continue
            if r84 and not HEAD.search(t) and (t in prot or cost[(c, t)] < a.r84_limit * nq):   # R8-4: heading cover does not remove a cheap text word; R11-1: nor a protected word, whatever it costs
                oh = only_headings(c, t, tr)
                if oh: events.append(["kept by R8-4", "v7 pass", c, t, cost[(c, t)], round(a.r84_limit * nq, 1), sorted(oh)]); continue
            gone(c, t, cur); cur = tr; events.append(["removed", "v7 pass", c, t, cost[(c, t)]])
    v11, gone11 = None, set()   # R11-1: every protected term of the joined blocks, with its cost and what was done with it; the terms the rule removed
    if a.protect_share:
        did = {(z[0], z[1]): "removed" if ["removed", "v7 pass"] + z in events else "kept: headings alone" if any(e[:4] == ["kept by R8-4", "v7 pass"] + z[:2] for e in events) else "kept: a test record needs it" for z in own11}
        v11 = {"protect_share": a.protect_share, "records_needed": round(a.protect_share * mg["total"], 1),
               "terms": [[c, t, cost[(c, t)], "never tested: " + fixed11[(c, t)] if (c, t) in fixed11 else "not tested: under the share" if cost[(c, t)] < a.protect_share * mg["total"] else did.get((c, t), "never tested: the last term of its block")] for c, t in order if t in prot],
               "costs_measured_again": again11}
        gone11 = {k for k, w in did.items() if w == "removed"}
        if a.cit_all: v11["cit_all"] = True   # R11-3; no key when the rule is off
        log(f"R11-1: {len(own11)} protected terms with at least {v11['records_needed']} records tested, {sum(x == 'removed' for x in did.values())} removed" + "".join(f"; {z[1]} ({z[2]}) {did[(z[0], z[1])]}" for z in own11))
    # R8-1: pruning on fresh costs, repeated until a pass removes nothing
    passes, sets, keep1 = [], None, None
    def Q(cu):   # the records of a string, from the record sets of its terms inside the string
        s = None
        for c in ids:
            u = set().union(*[v for k, v in sets[c].items() if k == "" or k in cu[c]]); s = u if s is None else s & u
        return s
    if r81:
        pm.phase = "R8-1 passes"
        sub = set(T) if a.evidence_share >= 1 else {t for t in T if int(hashlib.sha256(("r81:" + t).encode()).hexdigest(), 16) % 10000 < a.evidence_share * 10000}
        G = ((dev | val) if a.evidence == "devval" else dev) & sub; keep1 = ev(cur) & G
        def fetch(cu):   # one request per unprotected term, one per concept for the terms that cannot be removed
            out = {}
            for c in ids:
                fixed = [t for t in cu[c] if t in prot] if len(cu[c]) > 1 else list(cu[c]); out[c] = {}
                for k, g in ([("", fixed)] if fixed else []) + [(t, [t]) for t in cu[c] if t not in fixed]:
                    tr = dict(cu); tr[c] = g; r = pm.es(string(tr, sfx), SET_LIMIT); got = set(r.get("idlist", []))
                    if int(r["count"]) != len(got): return None
                    out[c][k] = got
            return out
        setsok = not a.no_sets
        while True:
            start = {c: list(v) for c, v in cur.items()}; N = pm.count(string(cur, sfx)) if sets is None else len(Q(cur))
            if passes and passes[-1]["records_after"] is None: passes[-1]["records_after"] = N
            if sets is None and setsok and N < SET_LIMIT:
                sets = fetch(cur)
                if sets is not None and len(Q(cur)) != N: sets = None
                if sets is None: setsok = False; log("R8-1: the record sets do not add up to the count of the string; costs are measured by fresh counts")
            mode = "record sets" if sets is not None else "fresh counts"; k = len(passes) + 1
            E = max(1, len(ev(cur) & sub)); fl = {"one": FLOOR * N, "ne": max(FLOOR * N, N / E), "2ne": max(FLOOR * N, 2 * N / E)}[a.floor]
            costs = []
            for c in ids:
                for t in cur[c]:
                    if t in prot or len(cur[c]) == 1: continue
                    tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]
                    costs.append((N - (len(Q(tr)) if sets is not None else pm.count(string(tr, sfx))), c, t))
            tested = sorted([z for z in costs if HEAD.search(z[2]) or z[0] >= fl], key=lambda z: -z[0])   # costliest first; ties keep block order
            acts, held1 = [], []
            for u, c, t in tested:
                if len(cur[c]) == 1: held1.append([c, t, u, "kept: the last term of its block"]); continue
                tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]
                if not keep1 <= ev(tr): held1.append([c, t, u, "kept: a reader test record would be lost"]); continue
                if r84 and not HEAD.search(t) and u < a.r84_limit * N:
                    oh = only_headings(c, t, tr)
                    if oh: acts.append(["kept by R8-4", f"R8-1 pass {k}", c, t, u, round(a.r84_limit * N, 1), sorted(oh)]); continue
                cur = tr; acts.append(["removed", f"R8-1 pass {k}", c, t, u])
            removed = [z for z in acts if z[0] == "removed"]
            if sets is not None and removed and pm.count(string(cur, sfx)) != len(Q(cur)):   # the sets must give what fresh counts give
                log("R8-1: set arithmetic and a fresh count disagree; the pass is redone on fresh counts"); cur, sets, setsok = start, None, False; continue
            events += acts
            passes.append({"pass": k, "costs_from": mode, "records": N, "test_records_found": len(ev(start) & sub), "floor_records": round(fl, 1),
                           "terms_measured": len(costs), "terms_tested": len(tested), "removed": [z[2:5] for z in removed],
                           "kept_by_R8-4": [z[2:5] for z in acts if z[0] != "removed"], "tested_and_kept": held1, "records_after": len(Q(cur)) if sets is not None else (None if removed else N)})
            log(f"R8-1 pass {k} ({mode}): {N} records, floor {fl:.1f}, {len(tested)} of {len(costs)} terms tested, {len(removed)} removed"
                + (": " + ", ".join(f"{z[3]} ({z[4]})" for z in removed) if removed else ""))
            if not removed: break
    # R11-4 (--shared): one term that satisfies two AND-ed concept blocks. For the records it finds, the second block asks nothing.
    # Two cases are looked for among the blocks as they stand after pruning: the same term in two blocks, and a subject heading
    # searched with its narrower headings (X[mh]) that finds every record of a heading of another block. The smallest change is
    # tried: the heading without its narrower headings (X[mh:noexp]), or the shared term taken out of one of the two blocks. It
    # is kept only if it passes the test of a limit as trial() has it, on the same test records, a loss counted together with
    # that of the limits already added. A protected term, a term that is never tested and the last term of a block stay.
    r114 = None
    if a.shared:
        pm.phase = "R11-4 shared terms"; r114 = {"cases": [], "records_before": None, "records_after": None}
        EXPL = re.compile(r'\s*("?[^"\[\]()]+?"?)\s*\[(mh|mesh|mesh terms)\]\s*$', re.I)
        stays = lambda c, t: "the term is protected" if t in prot else f"it is never tested ({fixed11[(c, t)]})" if (c, t) in fixed11 else "it is the last term of its block" if len(cur[c]) == 1 else None
        cases = []   # one per change that could be made
        for i, ci in enumerate(ids):
            for cj in ids[i + 1:]:
                for t in [x for x in cur[ci] if nk(x) in {nk(y) for y in cur[cj]}]:
                    u = next(y for y in cur[cj] if nk(y) == nk(t)); g = f"same:{ci}:{cj}:{nk(t)}"
                    cases += [{"kind": "same term", "group": g, "concept": ci, "term": t, "others": [[cj, u]], "change": "taken out of this block", "new_term": None},
                              {"kind": "same term", "group": g, "concept": cj, "term": u, "others": [[ci, t]], "change": "taken out of this block", "new_term": None}]
        for cj in ids:
            for t2 in cur[cj]:
                mm = EXPL.match(t2)
                if not mm: continue
                inside = [[ci, t1] for ci in ids if ci != cj for t1 in cur[ci] if HEAD.search(t1) and nk(t1) != nk(t2) and pm.count(f"({t1}) NOT ({t2})") == 0 and pm.count(f"({t1}) NOT ({mm.group(1)}[mh:noexp])") > 0]   # t2 finds every record of t1, and not every one without its narrower headings: only then does the change touch what the two blocks share
                if inside: cases.append({"kind": "heading with its narrower headings", "group": f"heading:{cj}:{nk(t2)}", "concept": cj, "term": t2, "others": inside,
                                       "change": "searched without its narrower headings", "new_term": f"{mm.group(1)}[mh:noexp]"})
        def changed(cu, k):
            c, t, new = k["concept"], k["term"], k["new_term"]
            return {**cu, c: [new if y == t else y for y in cu[c] if y != t or (new and new not in cu[c])]}
        N114 = pm.count(string(cur, sfx)) if cases else None; r114["records_before"] = N114; todo = []
        for k in cases:
            k["note"] = stays(k["concept"], k["term"])
            if k["note"]: k["changed"] = False; continue
            k["records_alone"] = pm.count(string(changed(cur, k), sfx)); todo.append(k)
        done = set()
        for k in sorted(todo, key=lambda k: k["records_alone"]):   # as the limits: the change that removes most records first
            there = [o for o in k["others"] if o[1] in cur[o[0]]]   # the terms of other blocks that made this a case and still stand
            if k["group"] in done or not there or k["term"] not in cur[k["concept"]] or len(cur[k["concept"]]) == 1:
                k["changed"] = False; k["note"] = "not tested: an earlier change settled this case" if k["group"] in done or not there else "not tested: after an earlier change the term is gone or is the last of its block"; continue
            tr = changed(cur, k); q = string(tr, sfx); n = pm.count(q); h = pm.hits(q, T); cut = 1 - n / N114 if N114 else 0
            lost, cl, gone_all = len(d0 - h), len(c0 - h), len(all0 - h); top = upper(gone_all, len(all0))
            ok = cut >= MIN_CUT and lost <= MAX_LOSS * len(d0) and ((len(c0) >= MIN_CIT and cl <= max(1, int(MAX_LOSS * len(c0)))) or (bool(a.cit_all) and len(ca0) >= MIN_CIT and not gone_all))
            k.update(cut=round(cut, 3), records_before=N114, records_after=n, dev_lost=f"{lost}/{len(d0)}", citation_dev_lost=f"{cl}/{len(c0)}", all_lost=f"{gone_all}/{len(all0)}", upper90=round(top, 4))
            if a.cit_all: k["citation_all_lost"] = f"{len(ca0 - h)}/{len(ca0)}"
            if ok and top >= a.limit_sure: ok = False; k["by"] = "R9-3"
            k["changed"] = ok; log(f"R11-4 {k['kind']}: {k['term']} ({k['concept']}) {k['change']}: {N114} -> {n} records, test records lost {gone_all}/{len(all0)} -> {'CHANGED' if ok else 'not changed'}")
            if ok:
                if k["new_term"] and k["new_term"] in tr[k["concept"]] and k["new_term"] not in hitsof[k["concept"]]: hitsof[k["concept"]][k["new_term"]] = pm.hits(f"({k['new_term']})", T) & (dev | val)
                if "n" in st92: st92["n"] -= N114 - n   # the running count of R9-2 follows the change
                cur, N114 = tr, n; done.add(k["group"]); gone11.add((k["concept"], k["term"]))   # as a term R11-1 removed: version 10 does not add it again as another form of a word that stayed
        r114["cases"] = [{x: y for x, y in k.items() if x != "group"} for k in cases]; r114["records_after"] = N114
        log(f"R11-4: {len(cases)} possible changes for terms that satisfy two blocks, {sum(bool(k.get('changed')) for k in cases)} made")
    # Version 10: how the string is written. The size that counts is that of the final string, with the limit on reviews.
    r102, r103, trimmed = None, None, None
    if a.spelling or a.covered:
        trimmed = pm.count(string(cur, sfx)); no_rev = a.no_reviews and docs["decision"] == "no"
        full = lambda cu: f"({string(cu, sfx)}) {NO_REVIEWS}" if no_rev else string(cu, sfx)
        pm.phase = "R10-2 spelling"; N10 = pm.count(full(cur))
        if a.spelling:   # R10-2: the other form of a word that stays, when a reader had proposed it and it brings records
            r102 = {"records_before": N10, "terms": [], "brought_nothing": []}; nh = lambda t: re.sub(r"[-\s]+", " ", nk(t)).strip()   # as PubMed reads it: a hyphen is a space
            for c in ids:
                keys, have = set().union(*[SP.keys(t) for t in cur[c]]), {nh(t) for t in cur[c]} | {nh(t) for cc, t in gone11 if cc == c}   # R11-1: a term the rule removed is not added again as another form of a word that stayed
                for x in sorted(m["stats"][c]["terms"], key=lambda x: -x["votes"]):
                    t = x["term"]
                    if nh(t) in have or not SP.keys(t) & keys: continue
                    have.add(nh(t)); tr = {**cur, c: cur[c] + [t]}; n1 = pm.count(full(tr)); beside = next(y for y in cur[c] if SP.same(y, t))
                    if n1 > N10: N10, n1 = pm.count(full(cur)), pm.count(full(tr))   # both asked again: one wrong answer must not add a form
                    if n1 > N10: r102["terms"].append([c, t, n1 - N10, beside]); cur, N10 = tr, n1
                    else: r102["brought_nothing"].append([c, t])
            r102["records_after"] = N10; log(f"R10-2: {len(r102['terms'])} other forms added" + (": " + ", ".join(f"{z[1]} ({z[2]}, beside {z[3]})" for z in r102["terms"]) if r102["terms"] else ""))
        if a.covered:   # R10-3: a term covered by another term of its concept is not written, when PubMed finds the same without it
            pm.phase = "R10-3 covered"; r103 = {"terms": [], "kept_after_count": [], "not_covered_in_pubmed": []}; out = []
            for c in ids:
                L = [lex(t) for t in cur[c]]
                for i, t in enumerate(cur[c]):
                    y = [j for j in range(len(L)) if j != i and lex_broader(L[j], L[i]) and not (lex_broader(L[i], L[j]) and i < j)]
                    if y: out.append([c, t, cur[c][min(y, key=lambda j: (any(k != j and lex_broader(L[k], L[j]) for k in range(len(L))), j))]])   # named: a term that nothing else covers
            alone = lambda zs: pm.count(" OR ".join(f"(({z[1]}) NOT ({z[2]}))" for z in zs)) if zs else 0   # records that have the term and not the one that covers it
            if alone(out): r103["not_covered_in_pubmed"] = [z for z in out if alone([z])]; out = [z for z in out if z not in r103["not_covered_in_pubmed"]]   # PubMed reads the term in another way than it is written: it stays
            h10 = pm.hits(full(cur), T) if out else None
            def without(drop): return {c: [t for t in cur[c] if [c, t] not in [z[:2] for z in drop]] for c in ids}
            same10 = lambda cu: pm.count(full(cu)) == N10 and pm.hits(full(cu), T) == h10
            if out and same10(without(out)): r103["terms"] = out
            else:
                for z in out:   # together they change something: one by one
                    if same10(without(r103["terms"] + [z])): r103["terms"].append(z)
                    else: r103["kept_after_count"].append(z)
            cur = without(r103["terms"]); by = {(z[0], z[1]): z[2] for z in r103["terms"]}
            if r102:   # a form that was added and is covered now stands only among the covered terms; "beside" names a term that is written
                r102["terms"] = [[z[0], z[1], z[2], by.get((z[0], z[3]), z[3])] for z in r102["terms"] if (z[0], z[1]) not in by]
            log(f"R10-3: {len(r103['terms'])} covered terms left out" + (f", {len(r103['kept_after_count'])} kept after the count" if r103["kept_after_count"] else "") + (f", {len(r103['not_covered_in_pubmed'])} kept because PubMed reads them in another way: {[z[1] for z in r103['not_covered_in_pubmed']]}" if r103["not_covered_in_pubmed"] else ""))
    pm.phase = "final string"
    q = string(cur, sfx); n = pm.count(q); h = pm.hits(q, T)
    for x in anchors8:   # R8-2: what the anchor adds to the final string
        c, t = x["concept"], x["term"]
        if not t: continue
        x["in_final_string"] = t in cur[c]; x["protected"] = t in prot
        if a.covered and any(z[:2] == [c, t] for z in r103["terms"]): x["left_out_as_covered"] = True
        if (x["added"] or x["protected"]) and t in cur[c] and len(cur[c]) > 1:
            tr = dict(cur); tr[c] = [y for y in cur[c] if y != t]; x["cost_in_final_string"] = n - pm.count(string(tr, sfx))   # a fresh count: a protected term has no record set of its own
    kept84 = []   # R8-4: each word kept, and the headings pruned after it that find the records it was kept for
    for i, e in enumerate(events):
        if e[0] != "kept by R8-4" or any(w["concept"] == e[2] and w["term"] == e[3] for w in kept84): continue
        same = [z for z in events[i:] if z[0] == e[0] and z[2:4] == e[2:4]]; rec = set().union(*[set(z[6]) for z in same])
        kept84.append({"concept": e[2], "term": e[3], "kept_in": [z[1] for z in same], "cost": e[4], "limit_records": e[5], "test_records_only_headings_find": sorted(rec),
                      "headings_pruned_in_its_place": [[z[3], z[4], z[1]] for z in events[i:] if z[0] == "removed" and z[2] == e[2] and HEAD.search(z[3]) and hitsof[e[2]][z[3]] & rec],
                      "in_final_string": e[3] in cur[e[2]]})
    for w in kept84: log(f"R8-4 kept {w['concept']} {w['term']} (cost {w['cost']}, limit {w['limit_records']}); headings pruned in its place: {[z[0] for z in w['headings_pruned_in_its_place']] or 'none'}")
    # R9-1: records typed "Review" are left out, unless the packet says the review includes documents other than primary studies
    n8, r91 = n, None
    if a.no_reviews:
        r91 = {"documents_file": os.path.basename(docs_f), "documents_sha256": R.sha(docs_f), "question_sha256": docs.get("question_sha256"),
               "packet_includes_other_documents": docs["decision"], "applied": docs["decision"] == "no", "clause": NO_REVIEWS, "records_before": n}
        if r91["applied"]:
            pm.phase = "R9-1 reviews"; raw = sorted({t for i, r in enumerate(readers) for t in M4.reader_terms(r, frame, lambda s: None, i + 1)[1]} - {pmid})
            q8, h8 = q, h; q = f"({q8}) {NO_REVIEWS}"; n = pm.count(q); h = pm.hits(q, T)
            r91.update(records_after=n, cut=round(1 - n / n8, 3) if n8 else 0, reader_test_records_before=len(h8), reader_test_records_lost=sorted(h8 - h),
                       reader_records_named=len(raw), reader_records_lost=sorted(pm.hits(f"({q8}) AND review[pt:noexp]", raw)))
            log(f"R9-1: {n8} -> {n} records, reader test records lost {len(h8 - h)}/{len(h8)}, records named by a reader lost {len(r91['reader_records_lost'])}")
        else: log("R9-1 skipped: the packet says that the review will include documents other than reports of primary studies")
    needed92 = [[k[0], k[1]] for k in kept92 if k[1] in cur[k[0]] and (len(cur[k[0]]) == 1 or not ev(cur) <= ev({**cur, k[0]: [y for y in cur[k[0]] if y != k[1]]}))]   # R9-2 judged them before cheaper terms were removed
    if a.near and st92["D"] and st92["n"] != (n8 if trimmed is None else trimmed): log(f"R9-2: the running count of the string is {st92['n']}, PubMed counts {n8 if trimmed is None else trimmed}")
    if trimmed is not None and N10 != n: log(f"R10: the count while the terms were chosen is {N10}, the count of the final string is {n}")
    # Layout: the final string as one balanced part per line. It must find the same number of records and the same test records.
    q1 = q; body = flat(q8 if r91 and r91["applied"] else q); lay = body + (f"\n{NO_REVIEWS}" if r91 and r91["applied"] else "") if body else None; layout = {"one_part_per_line": False, "string_before": q1}
    if lay:
        pm.phase = "layout"; nl, hl = pm.count(lay), pm.hits(lay, T); layout.update(lines=lay.count("\n") + 1, records=nl)
        if nl == n and hl == h: q = lay; layout["one_part_per_line"] = True
    log(f"layout: {'one part per line, ' + str(layout['lines']) + ' lines, same records' if layout['one_part_per_line'] else 'kept as it was: ' + ('no flat form' if not lay else f'the flat form finds {nl} records, not {n}')}")
    fe = pm.es(q).get("errorlist") if a.fix_errors else None
    v9 = {"fix_errors": a.fix_errors, "no_reviews": a.no_reviews, "empty_error_objects": empty9 if a.fix_errors else None,
          "final_string_errors": fe, "layout": layout, "r91_reviews_left_out": r91,
          "r92_near_terms_kept": dict(near92, terms=kept92, needed_in_the_final_string=needed92, records_by_subtraction=st92["n"]) if a.near else None,
          "r93_limits": {"largest_loss": a.limit_sure, "sure": CONF, "test_records": len(all0), "refused_by_this_rule": [x["id"] for x in decisions if x.get("by") == "R9-3"]} if a.limit_sure else None}
    if fe: log(f"PubMed returned an error object for the final string ({fe}): a term in it may be read in another way than it is written")
    v8 = {"rules": rules, "floor_option": a.floor, "r84_limit": a.r84_limit, "evidence": a.evidence, "evidence_share": a.evidence_share,
          "sets_allowed": not a.no_sets, "pubmed_cap": cap, "r81_test_records_protected": len(keep1) if r81 else None,
          "r82_text_anchors": anchors8 if r82 else None, "r83_trial_filter": r83_log, "r84_words_kept": kept84 if r84 else None,
          "v7_pass_removed": [e[2:5] for e in events if e[0] == "removed" and e[1] == "v7 pass"],
          "v7_pass_test_records_protected": {"dev": len(keep & dev), "val": len(keep & val)},
          "records_after_v7_pass": passes[0]["records"] if passes else (n8 if trimmed is None else trimmed),
          "r81_passes": passes if r81 else None, "r81_removed": sum(len(p["removed"]) for p in passes) if r81 else None,
          "pubmed_calls": dict(pm.calls), "pubmed_calls_total": sum(pm.calls.values())}
    res = {"merged_records": n0, "narrowed_records": nq, "records": n, "dev": f"{len(h & dev)}/{len(dev)}", "val": f"{len(h & val)}/{len(val)}",
           "floor": FLOOR, "held_by_floor": held, **({"held_by_floor_written": sum(t in cur[c] for c, t in held_terms)} if a.covered else {}), "duplicate_forms_merged": len(pairs), "test_records_found_by_narrowed_string": len(evid),
           "evidence_floor_on": r6, "dropped_no_evidence": len(noev), "terms": {c: len(cur[c]) for c in ids}, "final_terms": {c: list(cur[c]) for c in ids}, "length": len(q), "too_long": len(q) > LONG,
           "decisions": decisions, "anchors": anchors, "protected": sorted(prot), "saturation": m.get("saturation"), "string": q,
           "merged_forms": pairs, "words_dropped_no_evidence": noev, "test_order": [[c, t, cost[(c, t)]] for c, t in order], "v8": v8, "v9": v9,
           "v10": {"spelling": a.spelling, "covered": a.covered, "records_after_trimming": trimmed, "r102_other_forms": r102, "r103_covered_terms": r103}, **({"v11": v11} if a.protect_share else {}), **({"v11_shared": r114} if a.shared else {})}
    here = os.path.dirname(os.path.abspath(__file__))
    inputs = {f"{run}/{x}": f"{d}/{x}" for x in ("frame.json", "readers.json", "merge_v4_diag.json", "marginal_v4.json")}
    inputs.update({f"{el_label}/optional.json": f"{R.EV}/runs/{pmid}/{el_label}/optional.json", "input_packet.json": f"{R.EV}/data/extraction/{pmid}/input_packet.json"})
    if docs_f: inputs["documents.json"] = docs_f
    meta = {"pmid": pmid, "mode": "step 8 builder v10", "label": label, "strands": run, "elements": el_label, "ended": R.now(),
            "script_sha256": R.sha(os.path.abspath(__file__)), "rules": rules, "fix_errors": a.fix_errors, "no_reviews": a.no_reviews, "near": a.near, "near_limit": a.near_limit, "limit_sure": a.limit_sure, "spelling": a.spelling, "covered": a.covered, "floor": a.floor, "r84_limit": a.r84_limit,
            "evidence": a.evidence, "evidence_share": a.evidence_share, "sets_allowed": not a.no_sets, "pubmed_cap": cap, "pubmed_cap_from": caps,
            "depends_sha256": {x: R.sha(f"{here}/{x}") for x in DEPENDS},
            "inputs_sha256": {k: R.sha(v) for k, v in inputs.items()},
            "pubmed_calls": sum(pm.calls.values()), "pubmed_calls_by_phase": dict(pm.calls)}
    if a.test_answer: meta["test_answer"] = True   # the answer of the packet question was accepted for a test only
    if a.protect_share: meta["protect_share"] = a.protect_share   # R11-1; no key when the rule is off, as in version 10
    if a.cit_all: meta["cit_all"] = True    # R11-3; no key when the rule is off
    if a.shared: meta["shared"] = True      # R11-4; no key when the rule is off
    # written to a hidden folder beside the output folder (score_run.py does not see it) and renamed as the last step:
    # a run that failed leaves no folder, an existing folder is never written into, and a folder with the label is complete
    stage = f"{R.EV}/runs/{pmid}/.{label}.staging-{os.getpid()}"
    try:
        os.makedirs(stage)
        with open(f"{stage}/step8_v10.json", "w") as fh: json.dump(res, fh, indent=1)
        with open(f"{stage}/final_plan.txt", "w") as fh: fh.write("STIR-L4 Step 8 builder v10\n```\n" + q + "\n```\n")
        R.manifest(stage, meta)
        for i in range(6):   # OneDrive can hold the name of a folder deleted a moment ago: wait for it, up to 25 seconds
            err = RuntimeError(f"{root} appeared during the run; nothing was written into it")
            if not os.path.exists(root):
                try: os.rename(stage, root); break
                except OSError as e: err = e
            if i == 5: raise err
            time.sleep(5)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True); raise
    log(f"{label}: {n0} -> {nq} -> {n} records, dev {res['dev']}, val {res['val']}, {len(q)} characters; pairs {len(pairs)}, no-evidence words dropped {len(noev)} (R6 {'on' if r6 else 'off'}); "
        f"rules {rules or 'none'}, fix-errors {'on' if a.fix_errors else 'off'}, no-reviews {'off' if not r91 else 'on' if r91['applied'] else 'skipped'}, near terms kept {len(kept92) if a.near else 'off'}; {sum(pm.calls.values())} PubMed calls")

if __name__ == "__main__":
    main()
