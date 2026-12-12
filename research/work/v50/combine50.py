"""A replacement maximal-root manifest with independent full replay of changed parents."""
from publish50 import *
from rescue50 import AB,cross_labels,wave_labels,load50
def combine(name,labels):
    checks();dest=U/name;dest.mkdir(exist_ok=True)
    require(not (dest/'index.json').exists() and not (dest/'delta.json').exists(),'already sealed')
    f=prior();setup(f);base={k:f.ready[k] for k in f.maximal};before=set(f.ready)
    stages=['stage16','ladder-stage6'];docs,origins=validate_stage(f,stages)
    switches,attached=merge(f,docs)
    require(report8(f)['rows']==read(U/'release2/pressure.json')['rows'],'unexpected seed')
    allowed=set(map(rt,f.frontier()));initial=dict(f.trees)
    require(not allowed&set(initial),'initially solved')
    load50(f,labels)
    solutions={k:f.trees[k] for k in allowed if k in f.trees}
    # A nested proof may contain other valid boards. Bind only exact released
    # frontier boards here, to avoid silently changing the candidate strategy.
    f.trees=initial;f.trees.update(solutions);f.propagate()
    require(before<=set(f.ready),'regression')
    n=supplements(f,dest/'extra.json')
    report=report8(f)
    require(report['pending']==len(allowed)-len(solutions),'unexpected frontier drift')
    atomic(dest/'pressure.json',report);atomic(dest/'parent-paths.json',[f.paths[k].hex() for k in f.ready])
    changed=[];carried=[];profile=bytes.fromhex(ident8())
    for k in f.maximal:
        p=f.paths[k]
        if k in base and V.plan_json(p,base[k])==V.plan_json(p,f.ready[k]):
            g=V.plan_json(p,base[k])
            carried.append(validate8(g,required(V,g),profile,35).hex())
        else:changed.append(k)
    require(len(set(carried))==len(carried),'duplicate receipt')
    m=dict(profile=ident8(),previous=sha((F4/'delta.json').read_bytes()).hex(),roots=len(f.maximal),carried=len(carried),reused=carried,
        parents=len(f.ready),open=len(f.gaps),missing=report['pending'],bypassed=len(f.bypassed),new=len(changed),
        changes=switches,origins=origins,attached=attached,stages=stages,extra=n,inputs=labels,
        relay=len(solutions),all4=[seq(f.paths[k]) for k in f.ready if len(f.paths[k])==4])
    print('PROMOTE',len(solutions),len(changed),len(carried),len(f.ready),len(f.gaps),report['pending'],flush=True)
    f.maximal=changed
    publish(f,dest,min(len(changed),12),balanced=True)
    atomic(dest/'delta.json',m)
    print('SEALED',name,m['open'],m['missing'],flush=True)
if __name__=='__main__':combine(sys.argv[1],AB+wave_labels()+cross_labels()+sys.argv[2:])
