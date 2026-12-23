"""PubMed's similar articles of several records (rule R9-2 of the Step 8 builder v9).

A file of its own, because eutils.py is pinned by older builder configurations and sends every parameter once, while elink
answers each record by itself only when the parameter id is repeated. Same throttle, key and tool name as eutils.py.
"""
import json, subprocess, time, urllib.parse
import eutils as EU

def similar(ids, size=40):
    """{record: [the records PubMed lists as similar to it]}, up to `size` records in one request. The records themselves are left out of their own list."""
    out = {}
    for i in range(0, len(ids), size):
        part = [str(x) for x in ids[i:i + size]]
        p = [("dbfrom", "pubmed"), ("db", "pubmed"), ("cmd", "neighbor_score"), ("linkname", "pubmed_pubmed"), ("retmode", "json"), ("tool", EU.TOOL)] + [("id", x) for x in part] + ([("api_key", EU.API_KEY)] if EU.API_KEY else [])
        for k in range(7):
            EU._throttle(); got = {}
            r = subprocess.run(["curl", "-s", "-m", "120", "-X", "POST", EU.BASE + "elink.fcgi", "--data", urllib.parse.urlencode(p)], capture_output=True, text=True).stdout
            try:
                sets = json.loads(r)["linksets"]
                if any("ERROR" in x or "error" in x for x in sets): raise ValueError("PubMed reports an error for a record")   # asked again; a record without similar articles comes without one
                for x in sets:
                    me = str(x["ids"][0]); got[me] = [str(y["id"]) for d in x.get("linksetdbs", []) if d.get("linkname") == "pubmed_pubmed" for y in d["links"] if str(y["id"]) != me]
            except (ValueError, KeyError, TypeError, IndexError): got = {}
            if set(got) == set(part): break
            time.sleep(3 + 6 * k)
        else: raise RuntimeError(f"PubMed did not give the similar articles of {len(part)} records after 7 tries")
        out.update(got)
    return out
