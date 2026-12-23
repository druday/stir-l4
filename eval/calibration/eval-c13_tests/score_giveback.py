"""Scores change 1 (R11-1) by the criteria of eval-c13.md: built strings (off, on) and the certified strings with the same terms added."""
import json, math, os, re, sys
C="/private/tmp/claude-830597753/s/121023799933/scratchpad/epoch2/c1"; W=C+"/../../live/epoch2"; sys.path.insert(0,C+"/scripts")
import run_strands as S, score_run as SR
from concurrent.futures import ThreadPoolExecutor
rows={r["pmid"]:r for r in json.load(open(C+"/../rows.json"))}
def split(q):   # outermost parts, with the operator before each
    out,d,qt,cur,i=[],0,False,"",0
    while i<len(q):
        ch=q[i]
        if ch=='"': qt=not qt
        elif not qt: d+=(ch=="(")-(ch==")")
        m=re.match(r"\s+(AND|NOT)\s+",q[i:]) if not qt and d==0 else None
        if m: out+= [cur,m.group(1)]; cur=""; i+=m.end(); continue
        cur+=ch; i+=1
    return out+[cur]
def groups(q):   # every balanced bracket pair, as (start, end)
    st,qt,out=[],False,[]
    for i,ch in enumerate(q):
        if ch=='"': qt=not qt
        elif not qt and ch=="(": st.append(i)
        elif not qt and ch==")" and st: out.append((st.pop(),i+1))
    return out
def insert(q,t,own,others):
    has=lambda y,v: sum(x.lower() in y.lower() for x in v)
    g=[(a,b,has(q[a:b],own),has(q[a:b],others)) for a,b in groups(q)]; top=max([z[2] for z in g] or [0])
    if top<min(2,len(own)): return None
    a,b,_,_=min((z for z in g if z[2]==top),key=lambda z:z[1]-z[0]); return q[:a]+f"({t} OR {q[a:b]})"+q[b:]
def one(p):
    f=f"{C}/result_{p}.json"
    if os.path.exists(f): return json.load(open(f))
    man=json.load(open(f"{W}/runs/{p}/full_eval-c12_e2/manifest.json")); on=json.load(open(f"{C}/runs/{p}/v11_on/step8_v11.json")); off=json.load(open(f"{C}/runs/{p}/v11_off/step8_v11.json"))
    old=json.load(open(f"{W}/runs/{p}/full_eval-c12_e2/builder_root/runs/{p}/ensemble_v10/step8_v10.json"))
    s=json.load(open(f"{W}/runs/{p}/scores.json")); ex=s["arms"].get("executed") or {}; inc=sorted({r["pmid"] for r in json.load(open(f"{W}/data/extraction/{p}/pubmed_matches.json"))["reports"] if r.get("pmid")})
    ref=sorted(set(inc)-set(ex.get("missed",[]))); pm=S.PM(man["pubmed_cap"].replace("-","/"),set(man.get("blocked_pmids") or [p])|{p})
    cert=" ".join(SR.last_block(open(f"{W}/runs/{p}/full_eval-c12_e2/final_plan.txt").read()).split()); built=" ".join(old["string"].split())
    add=on["v11"]["r111_given_back"]["terms"]; note=[]
    if cert==built: q=on["string"]; note.append("certified as built")
    else:
        q=cert
        for c,t,_ in add:   # into the smallest bracket that holds most of the written terms of the concept
            q2=insert(q,t,old["final_terms"][c],[x for d,v in old["final_terms"].items() if d!=c for x in v])
            if q2 is None: note.append(f"no block for {t}")
            else: q=q2
    r={"pmid":p,"same_off":off["string"]==old["string"],"ref":len(ref),"note":note,"q_on":q,"cert_n":pm.count(cert)}
    for k,z in (("off",off["string"]),("on",on["string"]),("cert",cert),("cert_on",q)): r[k]=[len(pm.hits(z,ref)) if ref else 0,pm.count(z)]
    r["gained"]=sorted(pm.hits(q,ref)-pm.hits(cert,ref)) if ref else []
    json.dump(r,open(f,"w"),indent=1); return r
if __name__=="__main__":
    P=[p for p in rows if os.path.exists(f"{C}/runs/{p}/v11_on") and os.path.exists(f"{C}/runs/{p}/v11_off")]
    R=list(ThreadPoolExecutor(8).map(one,P)); print(len(R),"scored; string differs with the switch off:",[r["pmid"] for r in R if not r["same_off"]])
    for r in R:
        if r["gained"] or r["on"][0]!=r["off"][0] or any("no block" in x for x in r["note"]): print(rows[r["pmid"]]["rank"],r["pmid"],r["ref"],"built",r["off"],r["on"],"cert",r["cert"],r["cert_on"],r["note"])
    def s(n,z):
        z=[r for r in z if rows[r["pmid"]]["gate"]]; o=[n+f" ({len(z)})"]; N=sum(r["ref"] for r in z)
        for k in("off","on","cert","cert_on"):
            g=[r[k][1]/ (rows[r["pmid"]]["C"][1]/rows[r["pmid"]]["C"][2]) for r in z if rows[r["pmid"]]["size_ok"] and rows[r["pmid"]]["C"][2]]
            f=sum(r[k][0] for r in z); o.append(f"{k} {f}/{N} {f/N:.2%} {math.exp(sum(map(math.log,g))/len(g)):.2f}x under80 {sum(r[k][0]/r['ref']<.8 for r in z)}")
        print(" | ".join(o))
    k=lambda r:rows[r["pmid"]]["rank"]; s("all",R); s("odd",[r for r in R if k(r)%2]); s("even",[r for r in R if not k(r)%2]); s("1-31",[r for r in R if k(r)<=31]); s("32-50",[r for r in R if k(r)>31])
