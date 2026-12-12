"""Shared exact proof index, incremental AND/OR recovery and isolated work queue."""
from rate69 import *
def absorb(f,src,folder):
    load50(f,[str(folder)])
    for doc in pack(str(folder)):
        for d in doc['gaps']:
            a=bytes.fromhex(d['a']);z=src[rt(a[:-1])];b=a[-1]
            if b not in z or len(z[b]['miss'])>len(d['miss']):z[b]=d
def registers(f,cs):
    visited=set()
    def index(q,t):
        k=rt(q)
        if k in visited:return
        visited.add(k);f.trees.setdefault(k,t)
        if t[0]=='g':
            a=q+bytes([t[1]]);require(f.rank[rt(a)][:8]==list(t[2]),'frozen rank')
            for w,v in t[3].items():index(a+bytes([w]),v)
    for c in cs:
        g=c['graph'];q=bytes(g['path'])
        require(validate8(g,required(V,g),repair8.profile,35).hex()==c['digest'] and len(g['nodes'])==c['nodes'],'corrupt prior graph')
        index(q,V.from_json(g))
def initial69():
    t=time.monotonic()
    f=base69();fast55.history={}
    src=bootstrap(f)
    history=read(D68/'session.json')
    for name in history['labels']:absorb(f,src,D68/name)
    folders=[D67/n for n in read(D67/'verification.json')['labels']]+[D68/n for n in history['labels']]
    prev=read(D68/'verified.json')
    roots68=[]
    for h,v in prev['claims'].items():
        c=read(D68/'claims'/(h+'.json'))
        require(c['digest']==v and bytes(c['graph']['path']).hex()==h,'changed claim')
        roots68.append(c)
    blob=(D68/'partial.json.gz').read_bytes()
    require(sha(blob).hex()==read(D68/'coverage.json')['partial'],'support')
    registers(f,roots68+json.loads(gzip.decompress(blob)))
    return f,src,past(folders),t
def ledger(filename='pivot.json'):
    doc=read(D69/filename)
    require(doc['session']==BASE68 and doc['base']==HASH67 and doc['criterion']=='maximin' and doc['ms']==2100,'bad comparison')
    for r in doc['rows']:
        p=bytes.fromhex(r['p'])
        require(len(set(o['b'] for o in r['options']))==len(r['options'])==4 and sorted(r['options'],key=order)==r['options'],'options')
        for o in r['options']:
            require(len(o['after'])==len(o['ws'])==len(set(o['ws']))==8 and o['floor']==min(t['value']['rate'] for t in o['after']),'incomplete')
            for v,z in zip(o['ws'],o['after']):
                q=p+bytes([o['b'],v])
                require(rt(q)==rt(bytes.fromhex(z['q'])) and z['value']['ms']==2100,'score')
                seed[rt(q)]=z['value']
        yield p,r['old'],[o for o in r['options'] if o['floor']==r['options'][0]['floor']]
def apply_scores(f,src,file='pivot.json'):
    loaded=list(ledger(file))
    with local() as u:
        for p,old,offers in loaded:
            k=rt(p);r={}
            for o in offers:
                b=o['b'];a=p+bytes([b]);d=step(u,p,b)
                require(d and d['ws']==o['ws'],'order drift')
                r[b]=dict(a=a.hex(),ws=d['ws'],value=o['length'],miss=d['miss'])
                if not d['miss']:f.trees[k]=graft(u,p,b,d['ws'])
            src[k]=r
        f.trees.update(u.memo)
    return loaded
def batch(f,src,prior,name,qs,n=14,sec=12):
    safe69();require(qs and len(set(map(rt,qs)))==len(qs) and not set(map(rt,qs))&prior,'repeat')
    solve50.Adaptive=Retry
    dest=D69/name
    if not (dest/'summary.json').exists():
        for i in range(3):
            try:work(f,str(dest),qs,{},sec,1200,n);break
            except (TimeoutError,BrokenPipeError,RuntimeError) as e:
                print('RETRY',e,flush=True);safe69()
    require(read(dest/'summary.json')['complete'] and read(dest/'plan.json')['tasks']==[q.hex() for q in qs],'batch failed')
    absorb(f,src,dest);prior.update(map(rt,qs))
    safe69()
def prime():
    f,src,prior,t=initial69()
    offers=apply_scores(f,src)
    rows=[];jobs={};alternates=[]
    with local() as u:
        s=Solver(f,u,src)
        for q,old,opts in offers:
            r=[]
            for o in opts:
                a=q+bytes([o['b']]);ts={}
                for v in o['ws']:
                    sub=a+bytes([v])
                    if not u.direct(sub):ts.update(s.expand(sub))
                d=step(u,q,a[-1]);todo=[t for k,t in ts.items() if k not in prior and len(t)<34 and not tactic.exclude(t)]
                r.append((len(todo)+18*(len(ts)-len(todo)),len(d['miss']),a,todo,d['miss']))
            r.sort()
            print('SWITCH',seq(q),co(old),[(co(a[-1]),l,n,len(av)) for l,n,a,av,left in r],flush=True)
            rows.append([dict(a=a.hex(),cost=l,need=left,eligible=[i.hex() for i in av]) for l,n,a,av,left in r])
            chosen=next((z for z in r if z[3] and (z[2][-1]!=old or len(z[3])<=21)),None)
            if chosen:alternates.append(chosen)
        f.trees.update(u.memo)
    for l,n,a,ts,left in sorted(alternates):
        if len(jobs)+len(ts)>72:continue
        for q in ts:
            if rt(q) not in f.trees:jobs.setdefault(rt(q),q)
    atomic(D69/'first.json',rows)
    print('READY',time.monotonic()-t,len(jobs),flush=True)
    if jobs:batch(f,src,prior,'change',list(jobs.values()))
    with local() as u:
        s=Solver(f,u,src)
        for q,_,opts in offers:
            ts=s.expand(q)
            print('AFTER',seq(q),len(ts),flush=True)
    print('END CHANGE',flush=True)
if __name__=='__main__':prime()
