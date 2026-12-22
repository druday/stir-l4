"""Companion records of a review: does PubMed hold another document of the same review that the agents could see?

  python3 companions.py PMID ...      only reviews listed in docs/run_release.json

By code: every PubMed record that carries the review's registration number (title, abstract or any text field), with the
date it entered PubMed, set against the review's cap date. A record inside the cap is hidden from the agents of a
whole-flow run with run_full.py --block-pmid. Title searches for protocol papers without a number are read by a person or
by Claude, and the decision is written under 'read' in docs/companions.json by hand.
Rule: hide the documents of THIS review (its protocol paper, its preprint, a duplicate publication). An earlier edition
under another registration stays visible, because a real team would know it.
"""
import csv, json, os, re, sys, datetime
import xml.etree.ElementTree as ET
import eutils as E, run_stirl4 as R
EV = R.EV; OUT = f"{EV}/docs/companions.json"

def details(ids):
    out = []
    for a in ET.fromstring(E.efetch_xml(ids)).iter("PubmedArticle") if ids else []:
        d = next((x for x in a.iter("PubMedPubDate") if x.get("PubStatus") == "entrez"), None)
        out.append({"pmid": a.findtext(".//PMID"), "entered_pubmed": f"{int(d.findtext('Year'))}-{int(d.findtext('Month')):02d}-{int(d.findtext('Day')):02d}" if d is not None else "",
                    "title": "".join(a.find(".//ArticleTitle").itertext()), "types": [x.text for x in a.iter("PublicationType")]})
    return out

if __name__ == "__main__":
    allowed = {r["pmid"] for b in json.load(open(f"{EV}/docs/run_release.json"))["batches"] for r in b["reviews"]}
    frame = {r["pmid"]: r for r in csv.DictReader(open(f"{EV}/data/frame/frame.csv"))}
    book = json.load(open(OUT)) if os.path.exists(OUT) else {"rule": __doc__.split("Rule: ")[1].strip().replace("\n", " "), "reviews": {}}
    for p in sys.argv[1:]:
        if p not in allowed: sys.exit(f"{p} is not released")
        text = frame[p]["crd_ids"] + " " + open(f"{EV}/data/extraction/{p}/ai_extraction.json").read()
        crd = sorted({x.replace(" ", "") for x in re.findall(r"CRD\s?\d{8,}", text)}); cap = R.cap_date(p)
        ids = sorted({i for c in crd for i in E.esearch_ids(f'"{c}"[tw]')} - {p})
        recs = [dict(r, inside_cap=bool(r["entered_pubmed"]) and r["entered_pubmed"] <= cap) for r in details(ids)]
        old = book["reviews"].get(p, {})
        book["reviews"][p] = {"numbers": crd, "cap": cap, "records_with_the_number": recs, "hide": [r["pmid"] for r in recs if r["inside_cap"]],
                              "read": old.get("read", ""), "checked": datetime.date.today().isoformat()}
        print(p, "cap", cap, crd, "hide:", book["reviews"][p]["hide"] or "none", "| after the cap:", [r["pmid"] for r in recs if not r["inside_cap"]])
    json.dump(book, open(OUT, "w"), indent=1, ensure_ascii=False)
