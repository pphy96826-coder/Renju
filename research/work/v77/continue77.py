"""Priority batches continuing the audited s22 snapshot. Do not touch its claims."""
from smart import *
import shutil
def live(n,cycles):
    d=report('s22');before=set(dependencies(d))
    previous={};seen=set()
    started=time.monotonic()
    need(not (OUT/'live0.json.gz').exists(),'already has active evidence')
    with mp.get_context('fork').Pool(n)as pool:
        g=load()
        for i in range(cycles):
            if shutil.disk_usage(OUT).free<2*1024**3:break
            roots=dependencies(d);picks=[];count=0
            if not roots:break
            for q,ks in sorted(roots.items(),key=lambda item:(len(item[1]),item[0])):
                if len(ks)<=2 or group(q)=='G11' and len(ks)<=5:picks.append(q)
            selected=set().union(*(roots[q] for q in picks))
            tips=[q for q in queue(d,8) if canon(q)[0] in selected and len(q)<=30 and canon(q)[0]not in seen][:46]
            print('PLAN',i,len(roots),len(picks),len(tips),[seq(q)for q in tips[:2]],flush=True)
            acts=[];jobs={};rowname='live'+str(i)
            def add(q,bs):
                for b in bs:
                    if b in q:continue
                    a=q+bytes([b]);m=reply_mask(a)
                    if a in g.gaps or m is None:continue
                    acts.append(a);g.opt(a,'opts'+rowname)
                    for w in bits(m):
                        child=a+bytes([w]);k=canon(child)[0]
                        if k not in g.trials and not g.proof(child):jobs.setdefault(k,child)
            for q in tips:
                seen.add(canon(q)[0]);add(q,gate(q,10)[:10])
            # Re-evaluate wide or stalled early decisions. A lock is absolute.
            for q,ks in roots.items():
                if must(q)>=0:continue
                old,fails=previous.get(q,(len(ks),0))
                fails=fails+1 if len(ks)>=old else 0
                previous[q]=len(ks),fails
                if (i==0 and len(ks)>=15) or (fails==2 and q in picks) or (fails==3 and len(ks)>4):
                    known=set(a[-1] for a in g.options[colored(q)])
                    add(q,[b for b in gate(q,16) if b not in known][:3])
            if not jobs and not acts:break
            rows=list(pool.imap_unordered(do,jobs.values(),chunksize=4))
            for h,t,c in rows:g.add(bytes.fromhex(h),t,'wave'+rowname)
            dump(OUT/('wave'+rowname+'.json.gz'),rows);dump(OUT/('opts'+rowname+'.json.gz'),[a.hex()for a in acts])
            refresh(g);cand={};by={}
            for a in acts:
                if g.proof(a[:-1]) or len(g.gaps[a])>6:continue
                by[a]=set()
                for w in g.gaps[a]:
                    q=a+bytes([w]);k=canon(q)[0];cand[k]=q;by[a].add(k)
            hits=list(execute(pool,n,by,cand,boost))
            for h,t,*_ in hits:g.add(bytes.fromhex(h),t,'patch'+rowname)
            dump(OUT/('patch'+rowname+'.json.gz'),hits)
            refresh(g);g.report(rowname)
            d=report(rowname)
            print('BATCH',i,'remaining',len(dependencies(d)),'searched',len(jobs),'extra',len(hits),'elapsed',round(time.monotonic()-started,1),flush=True)
    g.report('s23');build(g,'live-proof',before)
if __name__=='__main__':live(int(sys.argv[1]),int(sys.argv[2]))
