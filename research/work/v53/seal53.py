"""Issue changes only when the entire strategy is justified. Never replace a registered suffix."""
from base53 import *
def promote53(f,part):
    rows,_=validate_stage(f,[str(HOME53/part)])
    docs={p:x for p,x in rows.items() if len(p)==4}
    require(all(rt(p) in f.gaps and rt(p[:2]) in f.gaps for p in docs),'already proved')
    switches={};before=set(f.ready)
    for p,x in docs.items():
        k=rt(p);t=V.from_json(x['graph']);b=t[1];a=p+bytes([b])
        require(t[0]=='g' and list(t[2])==f.rank[rt(a)][:8],'root order')
        if b!=f.actions[k]:
            switches[p.hex()]=dict(old=f.actions[k],new=b)
            f.actions[k]=b;f.source[k]=rt(a);f.ordered[k]=list(t[2][:4])
        for w in t[2]:
            q=a+bytes([w]);child=rt(q)
            if child in f.paths:
                require(child in f.ready,'cannot overwrite an unresolved tracked strategy')
                require(V.plan_json(q,f.ready[child])==V.plan_json(q,t[3][w]),'different shared strategy')
                print('SHARED',seq(f.paths[child]),'=>',seq(q),flush=True)
                continue
            f.trees[child]=t[3][w]
    f.propagate()
    require(not f.bypassed and before<=set(f.ready),'lost obligations')
    for p,x in docs.items():
        require(rt(p) in f.ready and V.plan_json(p,f.ready[rt(p)])==x['graph'],'serialized proof changed')
        print('MATCHED',seq(p),x['nodes'],flush=True)
    return switches,sorted(q.hex() for q in docs)
def phases(which):
    pair=read(HOME53/'paired.json')
    labels=['replay']+pair['labels']
    if which=='result':
        labels+=read(HOME53/'six-progress.json')['labels']
    phases=[read(HOME53/(s+'.json'))['stage'] for s in ['center','carry','north']]
    return labels,phases
def seal53(dest,labels,parts):
    guard53();f=restore53()
    seal51.HOME51=HOME53;seal51.SNAP=HASH52;seal51.promote=promote53
    seal51.seal(f,dest,labels,parts)
    root=HOME53/dest
    atomic(HOME53/('sealed-'+dest+'.json'),dict(release=dest,base=HASH52,sha256=sha((root/'delta.json').read_bytes()).hex()))
def rehearse():
    f=restore53()
    apply(f,[str(HOME53/s) for s in ['replay']+read(HOME53/'paired.json')['labels']])
    for stage in ['center-stage10','carry-stage1']:promote53(f,stage)
    print('CHECKED',len(f.ready),len(f.gaps),len(f.frontier()),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='check':rehearse()
    else:seal53(sys.argv[1],*phases(sys.argv[1]))

