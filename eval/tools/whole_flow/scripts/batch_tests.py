"""Counts for the tests of the short list, from stored files only (no model, no PubMed).
Usage: python3 tests_next_batch.py LABEL PMID...   e.g. full_eval-c17_e3 36889791 39724371 40053352 35236664 39379104
The numbers of batch 2 (eval-c17) are the baseline; the short list states the number each test must reach."""
import json, os, re, sys
W = "../../../../live/epoch3"; L = sys.argv[1]; P = sys.argv[2:]
RAT = f"{W}/rating_{L}"
def load(f):
    try: return json.load(open(f))
    except Exception: return None
tot = {}
def add(k, v): tot[k] = tot.get(k, 0) + int(bool(v))
for p in P:
    D = f"{W}/runs/{p}/{L}"
    if not os.path.exists(D + "/protocol.md"): print("=====", p, "\n   no protocol.md: not counted"); continue
    t = open(D + "/protocol.md").read()
    cut = re.split(r"(?im)^#+\s*what planning found", t)[0]          # the part the raters are shown
    f = (load(f"{RAT}/stirl4/{p}.json") or {}).get("fields", {}); txt = lambda k: (f.get(k) or {}).get("text", "") if isinstance(f.get(k), dict) else ""
    ai = load(f"{RAT}/ai/{p}.json") or {}; S = {x["id"]: x for x in ai.get("settled", [])}; R = ai.get("readers", [])
    pop = txt("population"); des = txt("design"); ctx = txt("context")
    o = {}
    # item 1
    o["population field names age and (country or setting)"] = bool(re.search(r"\b(age|ages|aged|adults?|children)\b", pop, re.I)) and bool(re.search(r"\b(countr\w+|setting\w*)\b", pop, re.I))
    o["settler: population lacks age, sex, country or setting"] = bool(re.search(r"\b(age|ages|aged|sex|gender|countr\w+|setting\w*)\b", S.get("population", {}).get("missing", ""), re.I)) and S.get("population", {}).get("score", 5) < 4
    o["language sentence under Context and not under design"] = bool(re.search(r"\blanguage", ctx, re.I)) and not re.search(r"\blanguage", des, re.I)
    # item 2
    o["protocol says none or neither is ranked first"] = bool(re.search(r"\b(?:none|neither|no (?:\w+ ){0,2}outcomes?)\b[^.\n]{0,40}\b(?:ranked|comes?|placed|put) first\b|\b(?:outcomes? (?:is|are) not|no outcome is|without) rank(?:ed|ing)\b", cut, re.I))
    o["settler: main outcomes lack a first or primary outcome"] = bool(re.search(r"\b(rank\w*|primary|prioriti\w+|first)\b", S.get("main_outcomes", {}).get("missing", ""), re.I))
    m = re.search(r"additional outcomes?\W{1,8}none[^.\n]*\.(?:[^.\n]*\.)?", cut, re.I) or re.search(r"(?:no|not any) additional outcomes?[^.\n]*\.(?:[^.\n]*\.)?", cut, re.I)
    o["'Additional outcomes: none' line"] = bool(m)
    o["its reason names a refusal or what was read"] = bool(m and re.search(r"declin|reject|refus|turned (?:it|them) down|did not want|chose not|decided against|(?:abstracts?|records?|studies|papers?|reports?) (?:read|seen|screened|found)|in planning|pilot", m.group(0), re.I))
    o["'Additional outcomes: none' with no reason at all"] = bool(m and not re.search(r"\b(?:because|since|as the|so that|objective|aim)\b", m.group(0), re.I))
    # item 3
    q = ((load(D + "/handover.json") or {}).get("builder_fields") or {}).get("Review question", "")
    o["rule 4 or protocol with 'if any' / 'if found'"] = bool(re.search(r"\b(?:if|where|when|should)\s+(?:any|found|identified|available|they exist|there are any|one is found|any (?:exist|are found))\b", (re.search(r"\(4\)(.*?)(?=\(5\)|$)", q, re.S) or [""])[0] + " " + des, re.I))
    r5 = (re.search(r"\(5\)(.*?)(?=\(6\)|$)", q, re.S) or ["", ""])[0]
    o["certified rule 5 speaks of reviews as a way to find studies"] = bool(re.search(r"reviews? (?:serve|are|were|will be)[^;.]*\b(?:find|sources?|trace|locate|identify|reference lists?|references)\b|to (?:find|trace|locate|identify) (?:\w+ )?studies|reference lists? of (?:\w+ )?reviews", r5, re.I))
    # item 4
    meth = re.split(r"(?im)^#+\s*methods", cut)[-1]
    o["pointers to an item or rule number in the methods"] = len(re.findall(r"\b(?:items?|rules?)\s+\(?\d+[a-d]?\b|\bsee \(?\d+[a-d]\b", re.sub(r"(?m)^#+.*$", " ", re.sub(r"\*\*\s*(?:Item\s+)?\d+[a-d]?[ ,.][^*\n]{0,80}\*\*", " ", meth, flags=re.I)), re.I))
    o["settler: stray sentence"] = sum(bool(re.search(r"\bstray\b|no subject|without its subject", x.get("missing", "") + " " + x.get("line", ""), re.I)) for x in S.values())
    fl = (load(f"{RAT}/work/{p}/manifest.json") or {}).get("flags") or []
    o["flag item_number_left"] = sum(x.get("flag") == "item_number_left" for x in fl)
    # item 5
    i9 = (re.search(r"(?im)^[#*\s>-]*(?:item )?9[ ,.:)].*?(?=^[#*\s>-]*(?:item )?10[ ,.:)])", cut, re.S) or [""])[0]
    o["item 9 names a source by kind alone or two names with 'or'"] = bool(re.search(r"\b(?:a|an|another|one|other|further|relevant|national|local|regional) (?:[\w-]+ ){0,4}(?:databases?|registers?|registries|repositor(?:y|ies)|servers?|websites?|web sites?)\b(?! of)|\b(?:or|and/or) (?:the )?(?:Scopus|Embase|Web of Science|CINAHL|PsycINFO|MEDLINE|Cochrane|CENTRAL|Google Scholar|LILACS|ERIC|medRxiv|bioRxiv|SSRN|Epistemonikos|ICTRP|ClinicalTrials\.gov|Global Health|AMED|SPORTDiscus|EconLit)\b|such as|for example|e\.g\.", i9, re.I))
    # item 6
    dec = (load(f"{D}/builder_root/runs/{p}/ensemble_v10/step8_v10.json") or {}).get("decisions") or []
    o["limits that 'lose' every test record"] = sum(1 for d in dec if (lambda a: len(a) == 2 and a[0] == a[1] and a[0] != "0")(str(d.get("all_lost") or "x").split("/")))
    els = {e.get("id"): e for e in (load(f"{D}/builder_root/runs/{p}/optional_v6/optional.json") or {}).get("elements") or []}
    neg = [d for d in dec if d.get("kind") != "humans" and re.match(r"[\s(]*NOT\b", str((els.get(d.get("id")) or {}).get("block") or ""), re.I)]
    o["proposed limits that begin with NOT"] = len(neg)
    o["of these, tested all the same (the figure is of the opposite limit)"] = sum(1 for d in neg if "cut" in d)
    try: rep = open(D + "/builder_report.txt").read()
    except Exception: rep = ""
    o["report or protocol gives a limit a loss of N of N test records"] = len(re.findall(r"\b(?:loses|lost|losing) ([1-9]\d*) of (?:the )?\1 test records", rep + "\n" + t, re.I))
    # eval-c19, W1: item headings on a line of their own, nothing called certified in the methods, and when the sources are searched
    NUMH = r"(?:Item )?\d{1,2}[a-d]?[.,:]? "
    o["c19 item 9 found by this script"] = bool(i9.strip())
    o["c19 item headings on a line of their own"] = len(re.findall(rf"(?m)^(?:#{{1,6}} +(?:\*\*)?|\*\*){NUMH}[^*\n]{{1,90}}(?:\*\*)?[ \t]*$", cut))
    o["c19 item headings on a plain line (no # and no **: the cleaning leaves their numbers in)"] = len(re.findall(r"(?m)^Items? \d{1,2}[a-d]?[.,:]? [^*\n.]{1,90}\.?[ \t]*$", cut))
    o["c19 item headings that run into their paragraph"] = len(re.findall(rf"(?m)^\*\*{NUMH}[^*\n]{{1,90}}\*\*[ \t]*\S", cut))
    try: cleaned = open(f"{RAT}/work/{p}/cleaned.md").read()
    except Exception: cleaned = ""
    body = re.split(r"(?im)^[ \t#*]*references?[ \t*:.]*$", cleaned)[0].split("\n"); inlist = lambda i: 0 <= i < len(body) and re.match(r"[ \t>*#-]*\d{1,2}[.)] ", body[i])
    o["c19 item numbers left at the start of a line of the cleaned text"] = sum(1 for i, l in enumerate(body) if re.match(r"[ \t>*#-]*(?:[Ii]tems? \d{1,2}[a-d]?\b|\d{1,2}[a-d]?[.,:]? [A-Z])", l) and not (inlist(i) and (inlist(i - 1) or inlist(i + 1)))) if cleaned else "no cleaned text"
    o["c19 the word certified in the methods"] = len(re.findall(r"\b[Cc]ertif\w+", meth))
    o["c19 flag trace_left"] = sum(x.get("flag") == "trace_left" for x in fl)
    at_start = bool(re.search(r"\b(?:when|as|once) (?:the )?(?:review|screening|work) (?:starts|begins|is started)|\b(?:start|beginning|outset) of the (?:review|screening)\b|\bat (?:the )?(?:review )?(?:start|outset|beginning)\b(?! of (?:each|its|the (?:database|source|record)))|\bbefore (?:the )?screening\b", i9, re.I))
    again = bool(re.search(r"\bbefore (?:the |any |each )?(?:final |main |data |first )?(?:analys[ei]s|synthes[ei]s|meta-analys[ei]s|pooling)\b|\bbefore (?:the )?(?:results|data|studies) are (?:analy[sz]ed|pooled|combined|synthesi[sz]ed)", i9, re.I) and re.search(r"\bagain\b|\bre-?run|\bupdat\w+|\brepeat\w*|\bsecond (?:time|search)\b|\btwice\b|\bonce more\b", i9, re.I))
    o["c19 item 9 says the sources are searched at the start and again before the analysis"] = at_start and again
    o["c19 item 9: searched at the start of the review"] = at_start; o["c19 item 9: searched again before the analysis"] = again
    # W2
    o["c19 protocol holds 'PubMed again'"] = len(re.findall(r"PubMed(?: searched)? again\b", cut))
    # W3 and W4: the settler's notes
    note = lambda k: (S.get(k, {}).get("missing", "") + " " + S.get(k, {}).get("line", ""))
    o["c19 settler: outcomes under a wide word are examples only, undefined or clutter"] = bool(re.search(r"\bexamples?\b|\bundefined\b|not defined|no definitions?\b|\bclutter|\bmuddy|illustrat", note("main_outcomes"), re.I)) and S.get("main_outcomes", {}).get("score", 5) < 4
    o["c19 any rater: outcomes under a wide word are examples only, undefined or clutter"] = any(re.search(r"\bexamples?\b|\bundefined\b|not defined|no definitions?\b|\bclutter|\bmuddy|illustrat", x.get("missing", "") + " " + x.get("line", ""), re.I) for x in [S.get("main_outcomes", {})] + [y for r in R for y in r.get("fields", []) if y.get("id") == "main_outcomes"])
    o["c19 settler: kinds of comparator or control not named (field under 4)"] = bool(re.search(r"\b(?:kinds?|types?|forms?)\b[^.]{0,40}\b(?:control|comparator|comparison)|\b(?:control|comparator)s?\b[^.]{0,60}\bnot (?:named|listed|specified|defined|stated)|\bunspecified (?:control|comparator)|\bno (?:explicit |clear )?list of (?:the )?(?:control|comparator)", note("comparator"), re.I)) and S.get("comparator", {}).get("score", 5) < 4
    # the two builder rules
    res8 = load(f"{D}/builder_root/runs/{p}/ensemble_v10/step8_v10.json") or {}; shared = (res8.get("v11_shared") or {}).get("cases")
    o["c19 limits added because no test record is lost and enough of all test records came through citations"] = sum(1 for d in dec if d.get("by") == "R11-3")
    o["c19 limits that lose no test record and are refused by the citation minimum alone"] = sum(1 for d in dec if d.get("kind") != "humans" and d.get("added") is False and isinstance(d.get("cut"), (int, float)) and d["cut"] >= 0.3 and str(d.get("all_lost") or "x").split("/")[0] == "0" and d.get("by") != "R9-3")
    o["c19 terms that satisfy two concepts: cases seen"] = len(shared) if shared is not None else "the build was made without the rule"
    o["c19 terms that satisfy two concepts: changes made"] = sum(1 for k in shared or [] if k.get("changed"))
    ft = res8.get("final_terms") or {}; nk = lambda x: x.replace('"', "").lower().strip(); ids = list(ft)
    o["c19 the built search still holds the same term in two concepts"] = sum(1 for i, a in enumerate(ids) for b in ids[i + 1:] for x in ft[a] if nk(x) in {nk(y) for y in ft[b]})
    # item 8
    a = [(x["score"], [r["fields"][i]["score"] for r in R]) for i, x in enumerate(ai.get("settled", []))]
    if a: o["settled mean"] = sum(s for s, _ in a) / len(a); o["readers' mean"] = sum(sum(r) / len(r) for _, r in a) / len(a)
    else: o["rating"] = "no rating file: the means and the counts from the settler's notes leave this review out"
    o["fields where the settler is outside both readers"] = sum(1 for s, r in a if s < min(r) or s > max(r))
    print("=====", p)
    for k, v in o.items():
        print(f"   {k}: {round(v, 2) if isinstance(v, float) else v}")
        if isinstance(v, bool): add(k, v)
        elif isinstance(v, int): tot[k] = tot.get(k, 0) + v
        elif isinstance(v, float): tot.setdefault(k, []).append(v)
print("===== all", len(P), "| with a protocol:", sum(os.path.exists(f"{W}/runs/{p}/{L}/protocol.md") for p in P))
for k, v in tot.items(): print(f"   {k}: {v if not isinstance(v, list) else round(sum(v) / len(v), 2)}")
