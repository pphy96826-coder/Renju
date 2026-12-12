"""Apply non-forcing templates to previously unverified replies, then replay the successes."""
from ledger import *
from transfer.api import v74_template,reduce_rows
from transfer.verify import replay
import multiprocessing as mp, time,sys,os
F=None
def apply(job):
    j,left=job;h=F.order[j];p=F.parents[h]
    checked=[];stats=Counter()
    for s in sorted(F.short[h],key=lambda s:(F.st[s][1],s)):
        if not left:break
        template=v74_template(F.st,s)
        if all(t[2]!=-3 for t in template):continue
        pts=list(bits(left));stats['templates']+=1;stats['compared']+=len(pts)
        # For many siblings the common-board proof is economical. For an isolated
        # cell, evaluate the candidate directly on that particular board.
        grouped=len(pts)>=12 and sum(t[2]==-3 for t in template)<=5
        if grouped:
            guess=reduce_rows(p,template,19,pts)['covered']
            stats['batch']+=1
        else:guess=pts
        accepted,detail=replay(p,template,19,guess) if guess else ([],{})
        if grouped:need(guess==accepted,'template transfer mismatch')
        stats['replayed_nodes']+=detail.get('nodes',0)
        if accepted:
            m=mask(accepted);checked.append([s,m])
            left^=m;stats['accepted']+=len(accepted)
            if grouped:stats['group_accepted']+=len(accepted)
    return j,checked,dict(stats),os.getpid()
def recheck(job):
    j,groups=job;h=F.order[j];p=F.parents[h];used=0;values={}
    for s,m in groups:
        need(s in F.short[h] and 0<m<=ALL and not m&(mask(p)|used),'bad template group')
        t=v74_template(F.st,s);ws=list(bits(m))
        verified,_=replay(p,t,19,ws)
        need(verified==ws,'template invalid')
        used|=m
        for w in ws:values[w]=t[-1][1]
    return j,values
def accept(f,proof,bonus,n):
    global F
    F=f;need(proof['source']==SOURCE,'template input')
    seen=set()
    with mp.get_context('fork').Pool(n) as pool:
        for j,val in pool.imap_unordered(recheck,proof['groups'],chunksize=3):
            need(j not in seen and 0<=j<len(f.order),'template duplicate')
            seen.add(j)
            for w,d in val.items():bonus[j][w]=min(bonus[j].get(w,36),d)
def run(n):
    global F
    F=Origin();before,holes,_=inventory(F,base(F))
    jobs=[(j,m) for j,m in holes.items() if F.short[F.order[j]]]
    jobs.sort(key=lambda j:-j[1].bit_count())
    t=time.monotonic()
    out=[];total=Counter();workers=set()
    with mp.get_context('fork').Pool(n)as pool:
        for ix,(j,rows,c,pid) in enumerate(pool.imap_unordered(apply,jobs,chunksize=2),1):
            total.update(c);workers.add(pid)
            if rows:out.append([j,rows])
            if ix%1000==0:print('transfer',ix,len(jobs),total['accepted'],round(time.monotonic()-t,2),flush=True)
    summary=dict(total,parents=len(jobs),positive=len(out),workers=len(workers),seconds=round(time.monotonic()-t,3))
    proof=dict(source=SOURCE,groups=sorted(out),stats=summary)
    print(summary,flush=True)
    write(OUT/'transfer.json.gz',proof)
if __name__=='__main__':run(int(sys.argv[1]))
