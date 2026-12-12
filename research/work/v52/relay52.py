"""Repair individual missing replies under line-matched Black actions, in both directions."""
from join52 import *
from layers50 import attach,consume
def guide(f,kind,checkpoint):
    info=read(HOME52/('repair'+str(checkpoint)+'.json'))
    axes=['axes-deep']+(['axes-early'] if kind=='low' else [])
    labels=[*info['inputs'],*info['labels'],*axes]
    direct=apply(f,[str(HOME52/s) for s in labels])
    left=set(map(rt,f.frontier()))
    grow(f)
    supplements(f);full=['../solver-v52/'+s for s in labels]
    consume(f,full)
    plan=read(HOME52/'cross.json')
    ranks={};seen=set()
    for name in full:
        for h in read(U/name/'plan.json')['tasks']:seen.add(rt(bytes.fromhex(h)))
    for claim in pack(str(HOME52/axes[-1])):
        p=bytes.fromhex(claim['path']);k=rt(p)
        if k in f.trees or k in direct or k not in left and k not in f.gaps:continue
        changes=len(f.gaps.get(k,[]))
        candidates={h['move']:h for h in plan['candidates'][p.hex()]}
        for d in claim['gaps']:
            a=bytes.fromhex(d['a'])
            if a[:-1]!=p or a[-1] not in candidates:continue
            hint=candidates[a[-1]]
            qs=[a+bytes([w]) for w in d['miss'] if rt(a+bytes([w])) not in f.trees]
            if len(qs)>2 or any(rt(q) in seen or len(q)>32 for q in qs):continue
            value=(len(qs),-changes,-len(p),-hint['common'],hint['outside_difference'],p,a[-1])
            ranks[value]=(a,d['ws'],hint,qs)
    return ranks,labels
def finish(f,proposals,name,stage):
    with tempfile.TemporaryDirectory(dir=HOME52) as td:
        u=Local8(td);u.counts=Counter()
        try:
            receipts={};hits={}
            for a,ws,hint,children in proposals:
                p=a[:-1];k=rt(p)
                if k in receipts:continue
                z,miss=attach(u,p,a[-1],ws)
                if miss:continue
                receipts[k]=u.issue(p,z)
                hits[p.hex()]=dict(hint=hint,children=[q.hex() for q in children],digest=receipts[k]['digest'],nodes=receipts[k]['nodes'])
            repair51.HOME51=HOME52;repair51.receipt(receipts,name)
            atomic(HOME52/(name+'.json'),dict(base=BASE,profile=ident8(),sources=stage,hits=hits))
            print('PATCHED',name,len(hits),Counter(v['hint']['kind'] for v in hits.values()),flush=True)
        finally:u.close()
def run(kind,index,cap):
    f=search52();d,labels=guide(f,kind,index)
    chosen=[];jobs={};count=Counter()
    for value,(a,ws,hint,qs) in sorted(d.items()):
        if len(jobs)+len(qs)>cap or count[rt(a[:-1])]>0:continue
        for q in qs:jobs.setdefault(rt(q),q)
        chosen.append((a,ws,hint,qs));count[rt(a[:-1])]+=1
    print('ELIGIBLE',len(d),len(chosen),len(jobs),Counter(len(x[3]) for x in chosen),flush=True)
    if jobs:
        guide50.library=Rich(f.trees)
        name='recheck-'+kind
        runbatch(f,str(HOME52/name),list(jobs.values()),11,1720,7,True)
        labels.append(name)
    finish(f,chosen,'patch-'+kind,labels)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))

