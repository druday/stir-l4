"""Time-capped PubMed for the STIR-L4 evaluation: a minimal MCP server over stdio (JSON-RPC 2.0).

Every query is bounded by PubMed's Create Date from 1800/01/01 to CAP_DATE (the review's last search
date), so nothing added to PubMed after the review's search can be retrieved; records are returned
only for PMIDs inside that bound, and BLOCK_PMIDS (the review's own record) is always removed.
Every call and its result are appended to LOG (JSONL), with the exact E-utilities parameters.

Environment: CAP_DATE (YYYY/MM/DD), BLOCK_PMIDS (comma-separated), LOG (path).
Tools: pubmed_search, pubmed_fetch, mesh_lookup (version 1); pubmed_related, pubmed_references, mesh_expand,
term_mine and block_audit (version 2, added for calibration version eval-c3; version 2.1 adds the OpenAlex
fallback for references). Version 1 is kept as
capped_pubmed_mcp_v1.py for the earlier runs.

Version 2.4 (capped_pubmed_mcp_v9.py) was for the assistant from calibration version eval-c9 on. Its other tools are those of
capped_pubmed_mcp.py, which stays as it was for the search readers and for earlier runs. New in block_audit: a string
written on several lines is read as one string, and a part that begins with NOT is a row of its own (what it takes out,
and which test records only it loses) instead of a piece of the last concept.

This file is version 4 of the dialogue tool (server version 2.5), for both arms from calibration version eval-c14 on: it is
capped_pubmed_mcp_v9.py (version 2.4) with one change. pubmed_fetch also gives authors (all when there are at most six, else
the first and "et al."), journal, year and DOI of each record, so that a paper can be cited. Only the record's own DOI
is read, never one from its reference list. All else is as in version 2.4, which the search builder and earlier runs keep.
Server version 2.6 (eval-c15): a pubmed_fetch reply stops before about 36,000 characters and names the records to fetch in a
further call (a longer reply reached the model only as its first lines); a NOT part on records labelled Review that loses no
test record carries a note that this is no test of the limit.
"""
from collections import Counter
from html import unescape
import json, os, re, sys, time, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eutils import _get

CAP = os.environ["CAP_DATE"]
BLOCK = {p.strip() for p in os.environ.get("BLOCK_PMIDS", "").split(",") if p.strip()}
LOG = os.environ["LOG"]
BOUND = {"datetype": "crdt", "mindate": "1800/01/01", "maxdate": CAP}

def log(rec):
    rec["time_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(LOG, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def esearch(term, retmax):
    p = {"db": "pubmed", "term": term, "retmode": "json", "retmax": retmax, "sort": "relevance", **BOUND}
    for attempt in range(5):
        r = json.loads(_get("esearch.fcgi", p, post=True)).get("esearchresult", {})
        if "count" in r and "idlist" in r: return p, r
        time.sleep(3 + 5 * attempt)  # PubMed answered with an error object (for example a backend failure)
    raise RuntimeError(f"PubMed returned no result for this search: {r.get('ERROR', r)}")

def summaries(ids):
    if not ids: return []
    r = json.loads(_get("esummary.fcgi", {"db": "pubmed", "id": ",".join(ids), "retmode": "json"}, post=True))["result"]
    return [{"pmid": i, "title": r[i].get("title", ""), "year": (r[i].get("pubdate", "") or "")[:4],
             "journal": r[i].get("source", "")} for i in ids if i in r]

def inside_cap(ids):
    """Keep only PMIDs whose Create Date is within the bound (checked by a bounded esearch on the uids)."""
    if not ids: return []
    p, r = esearch(" OR ".join(f"{i}[uid]" for i in ids), len(ids))
    ok = set(r["idlist"])
    return [i for i in ids if i in ok and i not in BLOCK]

def pubmed_search(query, retmax=20):
    retmax = max(0, min(int(retmax), 50))
    p, r = esearch(query, retmax)
    ids = [i for i in r["idlist"] if i not in BLOCK]
    out = {"count": int(r["count"]), "query_translation": r.get("querytranslation", ""),
           "date_bound": f"Create Date 1800/01/01 to {CAP}", "records": summaries(ids)}
    if r.get("errorlist") or r.get("warninglist"):
        out["pubmed_messages"] = {"errors": r.get("errorlist"), "warnings": r.get("warninglist")}
    return p, out

def _tag(xml, tag):
    """The text of the first element with this name, without markup inside it; empty when there is none."""
    m = re.search(rf"<{tag}(?:\s[^>]*)?>(.*?)</{tag}>", xml, re.S)
    return unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""

def citation(art):
    """Authors, journal, year and DOI of one PubmedArticle, as PubMed gives them; a field that PubMed does not give is empty."""
    art = re.sub(r"<ReferenceList>.*</ReferenceList>", "", art, flags=re.S)      # the works it cites have DOIs of their own
    al = re.search(r"<AuthorList[^>]*>(.*?)</AuthorList>", art, re.S)
    names = [_tag(a, "CollectiveName") or " ".join(x for x in (_tag(a, "LastName"), _tag(a, "Initials"), _tag(a, "Suffix")) if x)
             for a in re.findall(r"<Author(?:\s[^>]*)?>.*?</Author>", al.group(1), re.S)] if al else []
    names = [n for n in names if n]
    year = re.search(r"\d{4}", _tag(art, "PubDate"))                             # PubDate holds a Year or a MedlineDate such as "1998 Dec-1999 Jan"
    doi = (re.search(r'<ArticleId IdType="doi">(.*?)</ArticleId>', art, re.S) or re.search(r'<ELocationID[^>]*EIdType="doi"[^>]*>(.*?)</ELocationID>', art, re.S))
    return {"authors": ", ".join(names) if len(names) <= 6 else f"{names[0]} et al.", "journal": _tag(art, "ISOAbbreviation") or _tag(art, "MedlineTA"),
            "year": year.group(0) if year else "", "doi": unescape(doi.group(1)).strip() if doi else ""}

def pubmed_fetch(pmids):
    ids = [str(x).strip() for x in pmids][:20]
    ok = inside_cap([i for i in ids if re.fullmatch(r"\d+", i)])
    refused = [i for i in ids if i not in ok]
    recs = []
    if ok:
        xml = _get("efetch.fcgi", {"db": "pubmed", "id": ",".join(ok), "retmode": "xml"}, post=True)
        for art in re.findall(r"<PubmedArticle>.*?</PubmedArticle>", xml, re.S):
            pm = re.search(r"<PMID[^>]*>(\d+)</PMID>", art).group(1)
            t = re.search(r"<ArticleTitle>(.*?)</ArticleTitle>", art, re.S)
            ab = " ".join(re.sub(r"<[^>]+>", "", a) for a in re.findall(r"<AbstractText[^>]*>(.*?)</AbstractText>", art, re.S))
            mesh = re.findall(r'<DescriptorName[^>]*>(.*?)</DescriptorName>', art)
            recs.append({"pmid": pm, "title": re.sub(r"<[^>]+>", "", t.group(1)) if t else "", **citation(art),
                         "abstract": ab, "mesh_headings": mesh})
    kept, size = [], 0                                    # a reply over about 50,000 characters reaches the model only as its first lines
    for x in recs:
        size += len(json.dumps(x, ensure_ascii=False))
        if kept and size > 36000: break
        kept.append(x)
    later = [x["pmid"] for x in recs[len(kept):]]
    note = " ".join(n for n in ("PMIDs outside the date bound, or blocked, are not returned." if refused else "",
                                f"This reply holds {len(kept)} of {len(recs)} records, because of its length. Fetch the others in a further call: {', '.join(later)}." if later else "") if n)
    return {"pmids": ok}, {"records": kept, "not_returned": refused, "fetch_in_a_further_call": later, "note": note}

def mesh_lookup(term, retmax=10):
    p = {"db": "mesh", "term": term, "retmode": "json", "retmax": min(int(retmax), 20)}
    r = json.loads(_get("esearch.fcgi", p, post=True))["esearchresult"]
    ids = r["idlist"]; heads = []
    if ids:
        s = json.loads(_get("esummary.fcgi", {"db": "mesh", "id": ",".join(ids), "retmode": "json"}, post=True))["result"]
        for i in ids:
            if i in s:
                heads.append({"uid": i, "heading": (s[i].get("ds_meshterms") or [""])[0],
                              "entry_terms": s[i].get("ds_meshterms", [])[1:8],
                              "tree_numbers": [x.get("treenum") for x in s[i].get("ds_idxlinks", [])][:6],
                              "scope_note": (s[i].get("ds_scopenote") or "")[:400]})
    return p, {"count": int(r["count"]), "headings": heads}


def inside_cap_many(ids):
    out = []
    for k in range(0, len(ids), 200): out += inside_cap(ids[k:k + 200])
    return out

def elink(pmid, linkname):
    r = json.loads(_get("elink.fcgi", {"dbfrom": "pubmed", "db": "pubmed", "id": pmid, "linkname": linkname,
                                       "retmode": "json"}, post=True))
    for ls in r.get("linksets", []):
        for d in ls.get("linksetdbs", []):
            if d.get("linkname") == linkname: return [str(x) for x in d.get("links", [])]
    return []

def pubmed_related(pmid, retmax=20):
    pmid = str(pmid).strip(); retmax = max(1, min(int(retmax), 50))
    if not inside_cap([pmid]): return {"pmid": pmid}, {"error": "this PMID is outside the date bound or blocked"}
    ids = [i for i in elink(pmid, "pubmed_pubmed") if i != pmid][:300]
    ok = inside_cap_many(ids)[:retmax]
    return {"pmid": pmid, "linkname": "pubmed_pubmed"}, {"source": pmid, "n_related_inside_bound_listed": len(ok),
            "records": summaries(ok), "note": "PubMed's similar articles, in PubMed's order, within the date bound"}

def openalex_refs(pmid):
    """PMIDs of the works a record cites, from OpenAlex (used when PubMed has no reference links). No e-mail is sent."""
    import subprocess
    def get(url):
        out = subprocess.run(["curl", "-s", "-m", "60", url], capture_output=True, text=True).stdout
        return json.loads(out) if out.strip().startswith("{") else {}
    w = get(f"https://api.openalex.org/works/pmid:{pmid}?select=id,referenced_works")
    refs = [u.rsplit("/", 1)[-1] for u in w.get("referenced_works", [])]
    pmids = []
    for k in range(0, len(refs), 50):
        r = get("https://api.openalex.org/works?per-page=50&select=id,ids&filter=openalex_id:" + "|".join(refs[k:k + 50]))
        for x in r.get("results", []):
            pm = (x.get("ids") or {}).get("pmid")
            if pm: pmids.append(pm.rsplit("/", 1)[-1])
    return refs, pmids

def pubmed_references(pmid):
    pmid = str(pmid).strip()
    if not inside_cap([pmid]): return {"pmid": pmid}, {"error": "this PMID is outside the date bound or blocked"}
    ids, source, n_cited = elink(pmid, "pubmed_pubmed_refs"), "PubMed reference links", None
    if not ids:
        refs, ids = openalex_refs(pmid); source = "OpenAlex referenced works, mapped to PMIDs"; n_cited = len(refs)
    ok = inside_cap_many(ids)
    recs = []
    for k in range(0, len(ok), 100): recs += summaries(ok[k:k + 100])
    return {"pmid": pmid, "linkname": "pubmed_pubmed_refs", "fallback": "openalex referenced_works"}, {
            "source": pmid, "reference_source": source, "n_cited_works": n_cited, "n_references_with_pmid": len(ids),
            "n_inside_bound": len(ok), "records": recs,
            "note": "the works this record cites that are in PubMed, within the date bound"}

def _mesh_uid(heading):
    r = json.loads(_get("esearch.fcgi", {"db": "mesh", "term": f'"{heading}"[mh]', "retmode": "json"}, post=True))["esearchresult"]
    return r["idlist"][0] if r["idlist"] else None

def mesh_expand(heading, n_members=40):
    uid = _mesh_uid(heading)
    if not uid: return {"heading": heading}, {"error": "no MeSH heading with this exact name; use mesh_lookup first"}
    s = json.loads(_get("esummary.fcgi", {"db": "mesh", "id": uid, "retmode": "json"}, post=True))["result"][uid]
    kids = sorted({c for x in s.get("ds_idxlinks", []) for c in x.get("children", [])})
    names = []
    if kids:
        ks = json.loads(_get("esummary.fcgi", {"db": "mesh", "id": ",".join(map(str, kids[:100])), "retmode": "json"}, post=True))["result"]
        names = [(ks[str(k)].get("ds_meshterms") or [""])[0] for k in kids[:100] if str(k) in ks]
    name = (s.get("ds_meshterms") or [heading])[0]
    _, r_mh = esearch(f'"{name}"[mh]', 0); _, r_pa = esearch(f'"{name}"[pa]', 200)
    members = []
    if int(r_pa["count"]):
        xml = _get("efetch.fcgi", {"db": "pubmed", "id": ",".join(r_pa["idlist"]), "retmode": "xml"}, post=True)
        c = Counter()
        for art in re.findall(r"<PubmedArticle>.*?</PubmedArticle>", xml, re.S):
            c.update(set(re.findall(r"<NameOfSubstance[^>]*>(.*?)</NameOfSubstance>", art)))
        members = [{"substance": k, "records_of_200": v} for k, v in c.most_common(int(n_members)) if k != name]
    return {"heading": name}, {"heading": name, "tree_numbers": [x.get("treenum") for x in s.get("ds_idxlinks", [])],
            "narrower_headings": names, "pubmed_count_mh": int(r_mh["count"]), "pubmed_count_pa": int(r_pa["count"]),
            "members_by_pharmacological_action": members,
            "note": ("[mh] explodes the narrower headings. [pa] finds records indexed with any substance that has this "
                     "pharmacological action. The members are the substances most often indexed in a sample of 200 such records "
                     "(by relevance), so a member's text word can be added for records not yet indexed.") }

STOP = set("""a an and are as at be been between by for from had has have in into is it its of on or our than that the their
these this those to was were which with within without we not no can may also after before during both each more most
other such study studies patients patient results conclusions methods background objective aim aims using used use
compared group groups versus vs based effect effects associated including two one three significant significantly""".split())

def term_mine(pmids, top=30):
    ids = [str(x).strip() for x in pmids][:60]
    ok = inside_cap([i for i in ids if re.fullmatch(r"\d+", i)])
    mesh, chem, words, bigr = Counter(), Counter(), Counter(), Counter()
    if ok:
        xml = _get("efetch.fcgi", {"db": "pubmed", "id": ",".join(ok), "retmode": "xml"}, post=True)
        for art in re.findall(r"<PubmedArticle>.*?</PubmedArticle>", xml, re.S):
            mesh.update(set(re.findall(r"<DescriptorName[^>]*>(.*?)</DescriptorName>", art)))
            chem.update(set(re.findall(r"<NameOfSubstance[^>]*>(.*?)</NameOfSubstance>", art)))
            t = " ".join(re.findall(r"<ArticleTitle>(.*?)</ArticleTitle>", art, re.S) + re.findall(r"<AbstractText[^>]*>(.*?)</AbstractText>", art, re.S))
            toks = [w for w in re.findall(r"[a-z][a-z0-9\-]+", re.sub(r"<[^>]+>", " ", t).lower())]
            words.update({w for w in toks if w not in STOP and len(w) > 2})
            bigr.update({f"{a} {b}" for a, b in zip(toks, toks[1:]) if a not in STOP and b not in STOP})
    top = int(top)
    return {"pmids": ok}, {"n_records": len(ok), "not_used": [i for i in ids if i not in ok],
            "mesh_headings": mesh.most_common(top), "substances": chem.most_common(top),
            "title_abstract_words": words.most_common(top), "title_abstract_phrases": bigr.most_common(top),
            "note": "each count is the number of these records that contain the item"}

def _split(s, op):
    s = s.strip()
    while s.startswith("(") and s.endswith(")") and _balanced(s[1:-1]): s = s[1:-1].strip()
    out, d, cur, i = [], 0, "", 0
    while i < len(s):
        c = s[i]
        if c == '"':
            j = s.find('"', i + 1); j = len(s) - 1 if j < 0 else j; cur += s[i:j + 1]; i = j + 1; continue
        d += (c == "(") - (c == ")")
        if d == 0 and s[i:i + len(op)].upper() == op: out.append(cur.strip()); cur = ""; i += len(op); continue
        cur += c; i += 1
    out.append(cur.strip()); return [b for b in out if b]

def _balanced(s):
    d = 0
    for c in s.replace('\\"', ""):
        d += (c == "(") - (c == ")")
        if d < 0: return False
    return d == 0

def _whole(t):
    """Is the text one pair of brackets from its first to its last character?"""
    d, inq = 0, False
    for i, c in enumerate(t):
        if c == '"': inq = not inq
        elif not inq and c in "()":
            d += 1 if c == "(" else -1
            if d == 0: return i == len(t) - 1
    return False

def _bare(q):
    """The text without the brackets around all of it."""
    q = q.strip()
    while q.startswith("(") and _whole(q): q = q[1:-1].strip()
    return q

def _units(q):
    """[(operator, part)] of a string at its top level, from left to right; the first operator is empty, AND NOT is read as NOT."""
    out, buf, op, d, inq, i = [], "", "", 0, False, 0
    while i < len(q):
        c = q[i]
        if c == '"': inq = not inq
        elif not inq: d += (c == "(") - (c == ")")
        m = re.match(r"\s+(AND\s+NOT|AND|OR|NOT)(?=[\s(])", q[i:]) if d == 0 and not inq and c.isspace() and buf.strip() else None
        if m: out.append((op, buf.strip())); op, buf, i = "NOT" if "NOT" in m.group(1) else m.group(1), "", i + m.end(); continue
        buf += c; i += 1
    return out + [(op, buf.strip())]

def _parts(q):
    """The parts of a string in PubMed's reading, from left to right: [(AND or NOT, part)]. A group that stands first or after AND
    and holds only AND and NOT is opened, because (A NOT B) AND C finds what A AND C NOT B finds. An OR between parts belongs to
    what stands before it, so everything up to the last OR is one part."""
    u = _units(_bare(q)); k = max([i for i, (o, _) in enumerate(u) if o == "OR"], default=0)
    if k: u = [("", " ".join(f"{o} {t}".strip() for o, t in u[:k + 1]))] + u[k + 1:]
    out = []
    for i, (o, t) in enumerate(u):
        inner = _parts(t) if o != "NOT" and t.startswith("(") and _whole(t) else []
        if len(inner) > 1 and all(x == "AND" or x == "NOT" for x, _ in inner): out += inner
        else: out.append(("NOT" if o == "NOT" else "AND", t))
    return out

def _joined(parts):
    """The parts as one string: the AND parts first, then the NOT parts. It finds the same records."""
    b = lambda t: t if t.startswith("(") and _whole(t) else f"({t})"
    return " AND ".join(b(t) for o, t in parts if o == "AND") + "".join(f" NOT {b(t)}" for o, t in parts if o == "NOT")

def block_audit(query, test_pmids):
    query = " ".join(str(query).split())   # a string may be written on several lines
    tests = [str(x).strip() for x in test_pmids][:100]
    ok = inside_cap_many([t for t in tests if re.fullmatch(r"\d+", t)])
    refused = [t for t in tests if t not in ok]
    if not _balanced(query) or query.count('"') % 2:
        return {"query": query}, {"error": "brackets or quotation marks do not balance"}
    T = " OR ".join(f"{t}[uid]" for t in ok) or "0[uid]"
    def hits(q):
        _, r = esearch(f"({q}) AND ({T})", len(ok) or 1); return set(r["idlist"])
    def cnt(q):
        _, r = esearch(q, 0); return int(r["count"])
    total = cnt(query); found = hits(query)
    parts = _parts(query)
    if not any(o == "AND" for o, _ in parts): parts = [("AND", query)]
    out_blocks, n_terms = [], 0
    for bi, (op, b) in enumerate(parts):
        if op == "NOT":
            rest = _joined([x for k, x in enumerate(parts) if k != bi])
            row = {"block": f"NOT {b}", "kind": "takes records out", "records_removed": cnt(rest) - total, "test_records_lost_by_this_block": sorted(hits(rest) - found)}
            if re.search(r"\breview\s*\[(?:pt|publication type)", b, re.I) and not row["test_records_lost_by_this_block"]:
                row["note"] = ("No test record is labelled Review. If the test records were chosen as primary studies, with reviews taken out, this cannot show "
                               "what the limit loses: report it as not tested, not as a loss of 0.")
            out_blocks.append(row); continue
        bh = hits(b)
        terms = _split(b, " OR ") if all(o in ("", "OR") for o, _ in _units(_bare(b))) else [b]   # a mixed part is not audited term by term
        rows, th_all = [], []
        if len(terms) > 1:
            th_all = [hits(t) for t in terms[:max(0, 40 - n_terms)]]
        for ti, t in enumerate(terms[:len(th_all)]):
            n_terms += 1
            th = th_all[ti]
            others = set().union(*[x for k, x in enumerate(th_all) if k != ti]) if len(th_all) == len(terms) else None
            without = _joined([(o, " OR ".join(y for k, y in enumerate(terms) if k != ti)) if j == bi else (o, x) for j, (o, x) in enumerate(parts)])
            rows.append({"term": t, "records_alone": cnt(t), "records_added_to_string": total - cnt(without),
                         "test_records_found_by_term": len(th),
                         "test_records_only_this_term_finds_in_block": (len(th - others) if others is not None else "not computed (more than 40 terms)")})
        out_blocks.append({"block": b, "kind": "must match", "records": cnt(b), "test_records_found": len(bh),
                           "test_records_lost_by_this_block": sorted(set(ok) - bh), "terms": rows})
    return {"query": query, "test_pmids": ok}, {
        "string_records": total, "test_set_size": len(ok), "test_records_found": len(found),
        "test_records_missed": sorted(set(ok) - found),
        "records_per_test_record_found": round(total / len(found), 1) if found else None,
        "brackets_balanced": True, "blocks": out_blocks, "test_pmids_not_used": refused,
        "note": ("records_added_to_string is how many records the whole string loses if that term is removed. For a part that begins with NOT, "
                 "records_removed is how many records it takes out, and the test records under it are those that only this part loses. Counts are "
                 "computed by code within the date bound. Terms beyond the first 40 are not audited.")}

TOOLS = [
    {"name": "pubmed_search", "description": "Search PubMed (E-utilities esearch) and return the count, PubMed's query translation and up to retmax records (PMID, title, year, journal), sorted by relevance. Every search is bounded by Create Date 1800/01/01 to the planning date of this session.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "description": "PubMed search string, with field tags"}, "retmax": {"type": "integer", "description": "records to list, 0 to 50 (default 20)"}}, "required": ["query"]}},
    {"name": "pubmed_fetch", "description": "Fetch title, authors, journal, year, DOI, abstract and MeSH headings for up to 20 PMIDs (within the same date bound).",
     "inputSchema": {"type": "object", "properties": {"pmids": {"type": "array", "items": {"type": "string"}}}, "required": ["pmids"]}},
    {"name": "mesh_lookup", "description": "Look up Medical Subject Headings in the MeSH database: headings, entry terms, tree numbers and scope note.",
     "inputSchema": {"type": "object", "properties": {"term": {"type": "string"}, "retmax": {"type": "integer"}}, "required": ["term"]}},
    {"name": "pubmed_related", "description": "PubMed's similar articles for one PMID, in PubMed's order, within the date bound (up to 50).",
     "inputSchema": {"type": "object", "properties": {"pmid": {"type": "string"}, "retmax": {"type": "integer"}}, "required": ["pmid"]}},
    {"name": "pubmed_references", "description": "The cited references PubMed links to one record (for example an earlier systematic review), within the date bound. Use it to collect the included studies of earlier reviews.",
     "inputSchema": {"type": "object", "properties": {"pmid": {"type": "string"}}, "required": ["pmid"]}},
    {"name": "mesh_expand", "description": "For an exact MeSH heading: its narrower headings, its PubMed counts as [mh] and [pa], and, for a drug class, the substances most often indexed with that pharmacological action.",
     "inputSchema": {"type": "object", "properties": {"heading": {"type": "string"}, "n_members": {"type": "integer"}}, "required": ["heading"]}},
    {"name": "term_mine", "description": "For up to 60 PMIDs (for example a test set): the MeSH headings, substances, title and abstract words and two-word phrases they contain most often.",
     "inputSchema": {"type": "object", "properties": {"pmids": {"type": "array", "items": {"type": "string"}}, "top": {"type": "integer"}}, "required": ["pmids"]}},
    {"name": "block_audit", "description": "Audit a search string against a test set, by code: total records, test records found and missed, records per test record found, bracket check, for each AND block and each OR term its records, the records it adds and the test records it finds or loses, and for each NOT part the records it takes out and the test records it loses.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "test_pmids": {"type": "array", "items": {"type": "string"}}}, "required": ["query", "test_pmids"]}},
]
FN = {"pubmed_search": lambda a: pubmed_search(a["query"], a.get("retmax", 20)),
      "pubmed_fetch": lambda a: pubmed_fetch(a["pmids"]),
      "mesh_lookup": lambda a: mesh_lookup(a["term"], a.get("retmax", 10)),
      "pubmed_related": lambda a: pubmed_related(a["pmid"], a.get("retmax", 20)),
      "pubmed_references": lambda a: pubmed_references(a["pmid"]),
      "mesh_expand": lambda a: mesh_expand(a["heading"], a.get("n_members", 40)),
      "term_mine": lambda a: term_mine(a["pmids"], a.get("top", 30)),
      "block_audit": lambda a: block_audit(a["query"], a["test_pmids"])}

def reply(i, result=None, error=None):
    m = {"jsonrpc": "2.0", "id": i}
    if error: m["error"] = error
    else: m["result"] = result
    sys.stdout.write(json.dumps(m) + "\n"); sys.stdout.flush()

for line in sys.stdin:
    if not line.strip(): continue
    msg = json.loads(line); mid = msg.get("id"); meth = msg.get("method")
    if meth == "initialize":
        reply(mid, {"protocolVersion": msg.get("params", {}).get("protocolVersion", "2025-06-18"),
                    "capabilities": {"tools": {}}, "serverInfo": {"name": "capped_pubmed", "version": "2.6"}})
    elif meth == "tools/list":
        reply(mid, {"tools": TOOLS})
    elif meth == "tools/call":
        name = msg["params"]["name"]; args = msg["params"].get("arguments", {})
        try:
            params, out = FN[name](args)
            text = json.dumps(out, ensure_ascii=False)
            log({"tool": name, "arguments": args, "eutils_parameters": params, "result": out,
                 "result_sha256": hashlib.sha256(text.encode()).hexdigest()})
            reply(mid, {"content": [{"type": "text", "text": text}], "isError": False})
        except Exception as e:
            log({"tool": name, "arguments": args, "error": str(e)})
            reply(mid, {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True})
    elif meth == "ping":
        reply(mid, {})
    elif mid is not None:
        reply(mid, error={"code": -32601, "message": f"method not found: {meth}"})
