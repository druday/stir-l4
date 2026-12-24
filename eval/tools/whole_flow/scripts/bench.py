"""Benchmark: epoch 2 beside a label of epoch 3. python3 bench.py LABEL [PMID...]"""
import json,math,os,sys,statistics as st
R="../../../../live/"; L=sys.argv[1]; ps=sys.argv[2:] or open(R+"epoch2/order.txt").read().split()
def arm(ep,p,label):
    f=f"{R}{ep}/runs/{p}/compare.json"
    if not os.path.exists(f): return None
    b=json.load(open(f))["by_label"].get(label); a=b and b["arms"].get("C"); return a if a and a.get("scored") else None
def score(p):
    f=f"{R}epoch3/rating_{L}/ai/{p}.json"; f=f if os.path.exists(f) else f"{R}epoch3/rating_trial/ai/{p}.json" if L=="full_eval-c14_e3" else f
    return round(st.mean(x["score"] for x in json.load(open(f))["settled"]),2) if os.path.exists(f) else None
def total(n,rows):
    rows=[r for r in rows if r and r.get("recall") is not None]; f=sum(r["found_n"] for r in rows); g=sum(r["reference_n"] for r in rows); z=[r["size_ratio"] for r in rows if r.get("size_ratio")]
    print(f"{n}: {len(rows)} reviews, found {f}/{g} ({100*f/max(g,1):.1f}%), mean {100*st.mean(r['recall'] for r in rows):.1f}%, under 80%: {sum(r['recall']<.8 for r in rows)}, typical size {math.exp(st.mean(map(math.log,z))):.2f}x, over 1.5x {sum(i>1.5 for i in z)}, over 2x {sum(i>2 for i in z)} of {len(z)}" if rows and z else f"{n}: {len(rows)}")
A=[arm("epoch2",p,"full_eval-c12_e2") for p in ps]; B=[arm("epoch3",p,L) for p in ps]
if sys.argv[2:]:
    for p,a,b in zip(ps,A,B): f=lambda r: "-" if not r else f"{r['found_n']}/{r['reference_n']} {r['records']} rec {r.get('size_ratio')}x"; print(p,"| e2",f(a),"| now",f(b),"| protocol",score(p))
total("epoch 2",A); both=[(a,b) for a,b in zip(A,B) if a and b]
if both: total("epoch 2, same reviews",[a for a,_ in both]); total(L,[b for _,b in both])
W=set(json.load(open("../docs/yardstick_flags.json"))["weak"])   # reviews whose own search is a weak yardstick for size
if both:
    for name,keep in (("sound yardstick",lambda p: p not in W),("weak yardstick",lambda p: p in W)):
        sel=[(a,b) for p,a,b in zip(ps,A,B) if a and b and keep(p)]
        if sel: total(f"  {name}, epoch 2",[a for a,_ in sel]); total(f"  {name}, {L}",[b for _,b in sel])
if sys.argv[2:]: print("weak yardstick:",[p for p in ps if p in W])
s=[x for x in map(score,ps) if x]; print("protocol score, mean:",round(st.mean(s),2) if s else None,"n",len(s))
