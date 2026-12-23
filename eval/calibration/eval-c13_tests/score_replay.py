"""Replays of Step 8: the certified string against the stored build: required blocks, reference reports, records."""
import json, os, re, sys, glob
from concurrent.futures import ThreadPoolExecutor
SC="/private/tmp/claude-830597753/s/121023799933/scratchpad"; W=SC+"/live/epoch2"; sys.path.insert(0,SC+"/e13/s_on")
import run_strands as S, score_run as SR
from date_lines import no_dates, parts
rows={r["pmid"]:r for r in json.load(open(SC+"/epoch2/rows.json"))}
def one(d):
    p,arm,k=os.path.basename(d).split("_"); man=json.load(open(f"{W}/runs/{p}/full_eval-c12_e2/manifest.json")); pm=S.PM(man["pubmed_cap"].replace("-","/"),set(man.get("blocked_pmids") or [])|{p})
    ex=json.load(open(f"{W}/runs/{p}/scores.json"))["arms"].get("executed") or {}; inc={r["pmid"] for r in json.load(open(f"{W}/data/extraction/{p}/pubmed_matches.json"))["reports"] if r.get("pmid")}; ref=sorted(inc-set(ex.get("missed",[])))
    q=SR.last_block(open(d+"/final_plan.txt").read()); b=json.load(open(f"{W}/runs/{p}/full_eval-c12_e2/builder_root/runs/{p}/ensemble_v10/step8_v10.json"))["string"]; n=lambda s:sum(o=="AND" for o in parts(no_dates(s)[0])[1::2])+1
    c=rows[p]["C"]; rec=pm.count(q); base=c[1]/c[2] if c[2] else None
    return [p,arm,k,json.load(open(d+"/done.json"))["how"],f"AND parts built {n(b)} now {n(q)}",f"found {len(pm.hits(q,ref))}/{len(ref)} (epoch 2: {c[0]})",f"records {rec} (epoch 2: {c[1]})",f"size {rec/base:.2f}x (epoch 2: {c[2]})" if base else ""]
D=sorted(d for d in glob.glob(SC+"/e13/runs/*") if os.path.exists(d+"/done.json"))
for r in ThreadPoolExecutor(6).map(one,D): print(*r,sep=" | ")
