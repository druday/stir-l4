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
    i9 = (re.search(r"(?im)^\**\s*(?:item )?9[ ,.].*?(?=^\**\s*(?:item )?10[ ,.])", cut, re.S) or [""])[0]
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
