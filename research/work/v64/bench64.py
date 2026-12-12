"""Generate a common set of graded replacement options; all policies see the same unchanged snapshot."""
from jump64 import *
import os
def warm64(f,u):
    w=prepare63(f,u)
    original=plan55.supplements
    try:
        plan55.supplements=lambda obj:require(obj is f,'snapshot')
        for label in read(HOME63/'joint.json')['inputs']:w.ingest(str(HOME63/label))
    finally:plan55.supplements=original
    for e in read(HOME63/'rerouted.json')['rows']:
        if not e.get('retired'):continue
        p=bytes.fromhex(e['p'])
        for a in e['alternatives']:offer(w,p+bytes([a['move']]),a['ws'],a['miss'],30)
    return w
def setup64():
    f=load64()
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Local8(td);u.counts=Counter()
        try:w=warm64(f,u)
        finally:u.close()
    return f
def poolcase(g,todo):
    leaves=[q for ts in todo.values() for q in ts]
    def weight(x):
        seq=x['line'];n=max(len(os.path.commonprefix([seq,t]))//2 for t in leaves)
        return (x['why']=='double-threat',n,x['why'] in ('forced-defense','fork','swing'),-len(seq),seq)
    c=max(g['cases'],key=weight);h=c['line']
    root=max((q for q in todo if h.startswith(q)),key=len,default=None)
    require(root is not None,'orphan')
    return dict(trigger=c['why'],line=h,prefix=weight(c)[1],early=g['p'],root=root)
def gather(case):
    path=bytes.fromhex(case['line']);limit=len(path)-2
    if case['trigger']=='double-threat':limit=16
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Local8(td);u.counts=Counter();rows=[]
        try:
            # Stop at Black 5 so every trial keeps the same opening and Black 3.
            for i in range(4,limit+1,2):
                p=path[:i];b=path[i];d=step(u,p,b);w=path[i+1]
                require(d and not d.get('terminal') and w in d['ws'],'unranked route')
                before=[m for m in d['miss'] if m!=w]
                r=dict(i=i,b=b,ws=d['ws'],off=before,history=[])
                rows.append(r)
                if u.lookup(p):r['skip']='complete';continue
                if board(p) in u.pins or defense.block(p) is not None:r['skip']='forced';continue
                if defense.exclude(p):r['skip']='no-defense';continue
                hist=fast55.history.get(rt(p),{})
                for c in sorted(hist,key=lambda c:fast55.ranked(hist[c],i)):
                    if c==b or c in p:continue
                    if len(r['history'])>=3:break
                    x=step(u,p,c)
                    if not x or x.get('terminal') or defense.refutes(p,c,x['ws'])!=None:continue
                    r['history'].append(dict(move=c,miss=x['miss'],ws=x['ws']))
            valid=[r for r in rows if 'skip' not in r]
            early=[r for r in valid if r['i']<10]
            require(valid and early,'no candidates')
            def key(r):
                # Only evidence known before new calls. Prefer few orphaned White replies, avoid a blind endgame.
                left=sum(len(a['off']) for a in rows if a['i']<r['i'] and a['i']>=min(len(case['root'])//2,early[-1]['i']))
                holes=min([len(z['miss']) for z in r['history']]+[8])
                return (left+holes+(r['i']>=26)*3,abs(r['i']-16),-r['i'])
            order=dict(near=[r['i'] for r in valid[::-1]],early=[r['i'] for r in early[::-1]],
                middle=[r['i'] for r in sorted(valid,key=lambda r:(abs(r['i']-(limit-8)),-r['i']))],
                adaptive=[r['i'] for r in sorted(valid,key=key)])
            for k,v in order.items():order[k]=v[:3]
            common=min(len(case['root'])//2,early[-1]['i'])
            return dict(**case,choices=order,rows=rows,common=common)
        finally:u.close()
def propose(task):
    p,b=task
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Local8(td);u.counts=Counter()
        try:
            start=time.monotonic();opts=measure(u,p,1800,3,[b]);seen=set()
            results=[]
            for z in opts:
                c=z['move']
                if c in seen:continue
                seen.add(c);d=step(u,p,c)
                if not d or d.get('terminal'):continue
                if defense.refutes(p,c,d['ws']) is not None:continue
                if counter63.cut(p,c,d['ws'],lambda q,m:repair8.forest.rank.get(rt(q+bytes([m])),[])[:8]):continue
                results.append(dict(**z,ws=d['ws'],miss=d['miss']))
            print('CHOOSE',p.hex(),b,[len(a['miss']) for a in results],flush=True)
            return dict(p=p.hex(),b=b,options=results,seconds=round(time.monotonic()-start,4))
        finally:u.close()
def run():
    f=setup64()
    groups=read(HOME64/'jumps.json')['rows'];todo=read(HOME63/'joint.json')['todo']
    cases=[poolcase(g,todo) for g in groups]
    atomic(HOME64/'cohort.json',cases)
    with mp.get_context('fork').Pool(10) as pool:
        data=pool.map(gather,cases,chunksize=1)
        atomic(HOME64/'layout.json',data)
    tasks={}
    for x in data:
        path=bytes.fromhex(x['line'])
        for order in x['choices'].values():
            for i in order:tasks.setdefault((path[:i],path[i]),None)
    print('PROPOSALS',len(tasks),flush=True)
    with mp.get_context('fork').Pool(12) as pool:
        opts=pool.map(propose,list(tasks),chunksize=1)
    atomic(HOME64/'pool.json',dict(base=HASH63,profile=ident8(),trials=opts))
    print('END POOL',len(opts),flush=True)
if __name__=='__main__':run()
