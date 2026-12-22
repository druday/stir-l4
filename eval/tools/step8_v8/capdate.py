"""The date that caps PubMed for a review: its last search date (as adjudicated, see adjudicate.py).

Until 22 December 2026 the cap was read from eligibility_E2.json 'search_date_used', which is the date used for
criterion E2: the FIRST search date when the review reports one. For reviews that report an initial search and a
later update, that capped PubMed at the initial search, earlier than intended. One review had already been run and
scored that way (29183961: capped at 2014-03-20, last search 2016-08-17); its cap is kept, as a recorded deviation,
so that its strings and scores stay comparable across builder versions. All other reviews run before the fix
report one search date only, so their cap is unchanged.
"""
import json, os, re
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEPT = {"29183961": "2014-03-20"}

def cap_raw(pmid):
    """YYYY-MM-DD, or YYYY-MM when the review reports the month only."""
    if pmid in KEPT: return KEPT[pmid]
    d = f"{EV}/data/extraction/{pmid}"; last = ""
    if os.path.exists(f"{d}/ai_extraction.json"): last = json.load(open(f"{d}/ai_extraction.json"))["search"].get("search_date_last") or ""
    if os.path.exists(f"{d}/adjudication.json"): last = json.load(open(f"{d}/adjudication.json")).get("search_date_last", last)
    if not re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", last):
        last = json.load(open(f"{d}/eligibility_E2.json"))["search_date_used"]
    return last
