"""Test of the Step 8 words of eval-c13: a new conversation gets the epoch 2 transcript up to the first Step 8 reply, then the stored builder report
(with the new sentence on losses in arm new), and goes on with the simulated team until the search is certified. Usage: replay13.py PMID:ARM:K ..."""
import json, os, re, sys, threading
SC="/private/tmp/claude-830597753/s/121023799933/scratchpad"; W=f"{SC}/live/epoch2"; N=f"{SC}/e13"; sys.path.insert(0,f"{W}/scripts"); os.chdir(f"{W}/scripts")
import run_full as F
R=F.R
def report(pmid, text, arm):
    if arm!="new": return text
    D=[d for d in json.load(open(f"{N}/b/runs/{pmid}/v11_off/step8_v11.json"))["decisions"] if "cut" in d]; out=[]; k=0
    for l in text.split("\n"):
        m=re.match(r"- Limit \d+, .*?When it was tested, it removed .*?\(\d+ of the \d+ of them that came through reference lists\)\.",l)
        if m:
            a,b=D[k]["all_lost"].split("/"); assert f"loses {D[k]['dev_lost'].split('/')[0]} of the {D[k]['dev_lost'].split('/')[1]} test records of the first group" in m.group(0); k+=1
            l=m.group(0)+f" Over both groups together it loses {a} of the {b} test records that the joined blocks find."+l[m.end():]
        out.append(l)
    assert k==len(D),(k,len(D)); return "\n".join(out)
def one(pmid,arm,k):
    try:
        d=f"{N}/runs/{pmid}_{arm}_{k}"; src=f"{W}/runs/{pmid}/full_eval-c12_e2"; rows=[json.loads(l) for l in open(f"{src}/transcript.jsonl")]
        cut=next(i for i,r in enumerate(rows) if r["role"]=="builder"); rep=report(pmid,rows[cut]["text"],arm); os.makedirs(d); open(f"{d}/report.txt","w").write(rep)
        said=[r for r in rows[:cut] if r["role"] in ("stirl4","researcher") and r.get("phase")=="B"]; talk="\n\n".join(("ASSISTANT:\n" if r["role"]=="stirl4" else "TEAM:\n")+(r["text"] or "") for r in said)
        man=json.load(open(f"{src}/manifest.json")); cfg=R.mcp_config(d,",".join(sorted(set(man.get("blocked_pmids") or [])|{pmid})),man["pubmed_cap"])
        stir=R.Agent("stirl4",d,f"{N}/prompt_{arm}.txt",cfg); team=R.Agent("researcher",d,f"{src}/researcher_system_prompt.txt",None,tools=False); head="[Session resumed. This is the conversation so far, word for word. Nothing in it needs an answer.]\n\n"
        stir.send(head+talk+"\n\n[End of the conversation so far. The calibration quiz was passed. Reply with the one word READY.]")
        log=lambda role,text,**kw:R.transcript_add(f"{d}/transcript.jsonl",dict({"role":role,"text":text},**kw))
        log("builder",rep); out,_=stir.send(rep); log("stirl4",out,step=R.step_of(out)); first=True; how="cap"
        for i in range(12):
            msg=(head+talk+"\n\n[End of the conversation so far. The assistant's new message follows. Answer it as the team.]\n\n"+out) if first else out; first=False
            ans,_=team.send(msg); log("researcher",ans); out,_=stir.send(ans); log("stirl4",out,step=R.step_of(out))
            if F.certifies_search(ans): how="certified"; break
            if (R.step_of(out) or 0)>=9: how="step 9 without a line"; break
        fin,_=stir.send(R.FINAL_REQ); log("stirl4",fin,kind="final"); open(f"{d}/final_plan.txt","w").write(fin)
        json.dump({"pmid":pmid,"arm":arm,"k":k,"exchanges":i+1,"how":how},open(f"{d}/done.json","w")); print("done",pmid,arm,k,i+1,how,flush=True)
    except Exception as e: print("FAILED",pmid,arm,k,repr(e)[:300],flush=True)
if __name__=="__main__":
    F.setup_isolation(False); ts=[threading.Thread(target=one,args=(a.split(":")[0],a.split(":")[1],int(a.split(":")[2]))) for a in sys.argv[1:]]; [t.start() for t in ts]; [t.join() for t in ts]
