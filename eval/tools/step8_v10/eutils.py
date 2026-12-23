"""Small NCBI E-utilities client (curl-based: Python's SSL store fails on this machine).
No API key and no e-mail are sent; tool name identifies the study."""
import json, subprocess, time, urllib.parse
TOOL = "stir_l4_evaluation"
BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
_last = [0.0]

import fcntl, os, tempfile
LOCK = os.environ.get("STIRL4_EUTILS_LOCK", os.path.join(tempfile.gettempdir(), "stirl4_eutils.lock"))

def _api_key():
    """NCBI API key from the environment or from a key file (never logged). Default file: BIOS-Agent/BIOS/.env."""
    k = os.environ.get("NCBI_API_KEY", "").strip()
    if k: return k
    f = os.environ.get("STIRL4_NCBI_KEYFILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../BIOS/.env"))
    try:
        for line in open(f):
            if line.strip().startswith("NCBI_API_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""
API_KEY = _api_key()
GAP = 0.11 if API_KEY else 0.36  # NCBI allows 10 requests a second with a key, 3 without

def _throttle(gap=None):
    gap = GAP if gap is None else gap
    """One request at a time across every process on this machine (NCBI allows 3 a second without a key)."""
    with open(LOCK, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0); t = f.read().strip()
        wait = gap - (time.time() - (float(t) if t else 0.0))
        if wait > 0: time.sleep(wait)
        f.seek(0); f.truncate(); f.write(repr(time.time())); f.flush()
        fcntl.flock(f, fcntl.LOCK_UN)

def _get(endpoint, params, post=False):
    params = dict(params, tool=TOOL)
    send = dict(params, api_key=API_KEY) if API_KEY else params  # the key is sent, never stored or logged
    for attempt in range(7):
        _throttle()
        cmd = ["curl", "-s", "-m", "120", "-X", "POST", BASE + endpoint, "--data", urllib.parse.urlencode(send)]
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
        _last[0] = time.time()
        bad = (not out or "API rate limit" in out or "<ERROR>" in out[:300] or "Server Error" in out[:400]
               or (params.get("retmode") == "json" and not out.lstrip().startswith("{"))
               or (endpoint == "esearch.fcgi" and params.get("retmode") == "json" and '"esearchresult"' not in out))   # now and then an answer holds no result
        if not bad:
            return out
        time.sleep(3 + 6 * attempt)  # NCBI asks for a pause of about 30 s after a 502
    raise RuntimeError(f"E-utilities failed: {endpoint} {str(params)[:200]}")

def esearch_ids(term, db="pubmed"):
    r = json.loads(_get("esearch.fcgi", {"db": db, "term": term, "retmode": "json", "retmax": 10000}, post=True))
    res = r["esearchresult"]
    if int(res["count"]) > 10000:
        raise RuntimeError("more than 10,000 hits; split the date range")
    return res["idlist"]

def count(term, db="pubmed"):
    r = json.loads(_get("esearch.fcgi", {"db": db, "term": term, "retmode": "json", "rettype": "count"}, post=True))
    return int(r["esearchresult"]["count"])

def efetch_xml(ids, db="pubmed"):
    return _get("efetch.fcgi", {"db": db, "id": ",".join(ids), "retmode": "xml"}, post=True)

def pmc_to_pmid(pmcids):
    """PMC uids (numeric) -> {pmc uid: pmid} via esummary."""
    out = {}
    for i in range(0, len(pmcids), 200):
        r = json.loads(_get("esummary.fcgi", {"db": "pmc", "id": ",".join(pmcids[i:i+200]), "retmode": "json"}, post=True))
        for uid in r["result"].get("uids", []):
            for a in r["result"][uid].get("articleids", []):
                if a.get("idtype") == "pmid" and a.get("value") not in (None, "", "0"):
                    out[uid] = a["value"]
    return out
