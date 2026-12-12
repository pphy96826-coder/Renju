"""Rank untried Black alternatives, test a few serious replies, saturate only promising actions."""
from engine78 import *
from smart import refresh
from explore import probes
from release import build
from agenda import execute
from checklocks import guard
import shutil
def screen78(job):
    a,ws=job
    out=[]
    for w in ws:
        q=a+bytes([w]);t,c=query(q,17,43000,9,must(q))
        out.append((q.hex(),t,c))
    return a,out
def select78(g,ranks,targets,pool,tag,count=2):
    seen=set();jobs=[];index={};quals=defaultdict(list)
    samples={};probed=0
    for q in targets:
        for i,(b,val,depth,pv)in enumerate(ranks.get(q.hex(),[])):
            a=q+bytes([b])
            if a in seen or a in g.gaps:continue
            seen.add(a);m=reply_mask(a)
            if m is None:continue
            ws=probes(a,list(bits(m)))
            if len(pv)>1 and m>>pv[1]&1:ws=list(dict.fromkeys([pv[1]]+ws))
            known=0;fresh=[]
            for w in ws:
                x=a+bytes([w])
                if g.proof(x):known+=1
                elif canon(x)[0]not in g.trials:fresh.append(w)
            jobs.append((a,fresh));index[a]=(i,len(ws),known,m.bit_count())
    for a,rows in pool.imap_unordered(screen78,jobs):
        i,total,yes,num=index[a];probed+=len(rows)
        failed=total-yes-sum(bool(t)for _,t,_ in rows)
        for h,t,c in rows:
            if t:samples[h]=(h,t,c)
        qualifies=(failed<=min(4,total//2) or num<=2 or (i==0 and failed<total))
        if qualifies:quals[a[:-1]].append((int(num>2),failed,i,a))
    for h,t,c in samples.values():g.add(bytes.fromhex(h),t,'patchsample'+tag)
    dump(OUT/('patchsample'+tag+'.json.gz'),list(samples.values()))
    acts=[]
    for q in targets:
        for _,fail,i,a in sorted(quals[q])[:count if len(q)<=6 else 1]:
            if fail<=3 or i==0 or not any(x[-1] for x in quals[q]):acts.append(a)
    print('SCREEN',tag,len(jobs),probed,len(samples),len(acts),flush=True)
    return acts
def expand78(g,acts,pool,tag):
    targets={};total=0
    for a in dict.fromkeys(acts):
        g.opt(a,'opts'+tag)
        for w in bits(reply_mask(a)):
            q=a+bytes([w]);k=canon(q)[0];total+=1
            if k not in g.trials and not g.proof(q):targets.setdefault(k,q)
    print('EXPAND',tag,len(acts),total,len(targets),flush=True)
    rows=list(pool.imap_unordered(do,targets.values(),chunksize=4))
    for h,t,c in rows:g.add(bytes.fromhex(h),t,'wave'+tag)
    dump(OUT/('wave'+tag+'.json.gz'),rows)
    dump(OUT/('opts'+tag+'.json.gz'),[a.hex()for a in acts])
    refresh(g)
    return rows
def save(g,tag):
    g.report(tag)
    doc=report(tag);deps=dependencies(doc)
    print('MARK',tag,len(deps),dict(Counter(group(k)for k in deps)),len(set().union(*deps.values())),round(time.monotonic()-t0,1),flush=True)
    return doc
def enhance(g,doc,acts,pool,n,tag,width=4):
    dependencies_by_q=dependencies(doc)
    relevant=set().union(*dependencies_by_q.values())
    tips={canon(bytes.fromhex(h))[0]:bytes.fromhex(h)for h in doc['frontier']}
    dependencies_by_action={};candidates={}
    for a in acts:
        if g.proof(a[:-1]) or len(g.gaps[a])>width:continue
        unmet={};valid=True
        for w in g.gaps[a]:
            q=a+bytes([w])
            if g.choices(q):
                valid=False;continue
            unmet[canon(q)[0]]=q
        if valid and unmet:dependencies_by_action[a]=set(unmet)
        candidates.update(unmet)
    for q,ks in dependencies_by_q.items():
        if len(ks)<=4:
            for k in ks:candidates[k]=tips[k]
    for k in list(candidates):
        if k in completed:candidates.pop(k)
    merged={**dependencies_by_q,**dependencies_by_action}
    out=list(execute(pool,n,merged,candidates,boost))
    for h,t,*_ in out:
        q=bytes.fromhex(h);completed.add(canon(q)[0]);g.add(q,t,'patch'+tag)
    dump(OUT/('patch'+tag+'.json.gz'),out)
    print('PATCH',tag,len(out),sum(bool(r[1])for r in out),flush=True)
    refresh(g)
def run(n):
    global t0,completed
    t0=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        while not (OUT/'s23.json.gz').exists():
            time.sleep(2)
        before=report('s23');prev=set(dependencies(before));g=load()
        ranks=report('ranks78')
        completed={canon(bytes.fromhex(h))[0] for path in OUT.glob('patch*.json.gz')if 'sample' not in path.name for h,t,*_ in read(path)}
        start=save(g,'init78')
        for i in range(3):
            tag='p78'+str(i)
            if i==0:qs=list(dependencies(start))
            elif i==1:qs=[q for q in ordered(start) if len(q)<=10 and group(q) not in ('H9','G9') or q.startswith(pos('H8 G9 G7 I9 F7'))]
            else:qs=[q for q in ordered(start)if group(q)in('H9','G9') and not q.startswith(pos('H8 G9 G7 I9 F7'))]
            qs=[q for q in qs if q.hex()in ranks and not g.proof(q)]
            acts=select78(g,ranks,qs,pool,tag,3 if i==0 else 2 if i==1 else 1)
            rows=expand78(g,acts,pool,tag)
            start=save(g,'pre'+tag)
            enhance(g,start,acts,pool,n,tag,5 if i<2 else 3)
            start=save(g,tag)
    build(g,'claim78a',prev)
if __name__=='__main__':run(int(sys.argv[1]))
