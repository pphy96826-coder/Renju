"""Re-issue only changed maximal subgraphs. The incremental manifest refers to fold3 for unchanged roots."""
from priority8 import *
def gain():
    f=restart3();target=J8/'fold4';target.mkdir(exist_ok=True)
    require(not (target/'index.json').exists(),'already published')
    for i in range(200):
        if (J8/'priority/summary.json').exists():break
        require(live8(),'paused');time.sleep(1)
    require(read(J8/'priority/summary.json')['complete'],'missing priority shard')
    count=supplements(f,target/'extra.json');baseline=set(f.ready);prior=set(f.maximal)
    old={k:V.plan_json(f.paths[k],f.ready[k]) for k in prior}
    before=f.frontier();deep8.existing={rt(x) for x in before}
    progress=attach8(f,['priority']);expanded=internal(f,['priority']);f.propagate()
    require(baseline<=set(f.ready),'lost proof')
    report=report8(f);atomic(target/'pressure.json',report)
    atomic(target/'parent-paths.json',[f.paths[k].hex() for k in f.ready])
    profile=bytes.fromhex(ident8());changed=[];carried=[]
    for k in f.maximal:
        if k in prior and V.plan_json(f.paths[k],f.ready[k])==old[k]:
            g=old[k];carried.append(validate8(g,required(V,g),profile,35).hex())
        else:changed.append(k)
    require(len(set(carried))==len(carried),'repeated id')
    delta=dict(profile=profile.hex(),labels=['priority'],previous=len(prior),previous_parents=len(baseline),parents=len(f.ready),roots=len(f.maximal),
          replay=len(changed),reused=carried,rank_supplement=count,summary=progress,internal=expanded,open=len(f.gaps),missing=report['pending'],bypassed=len(f.bypassed))
    print('GAIN',progress,expanded,len(changed),len(carried),len(f.ready)-len(baseline),report['pending'],flush=True)
    f.maximal=changed;publish(f,target,10,balanced=True)
    atomic(target/'delta.json',delta)
    print('DELTA4',delta['parents'],delta['open'],delta['missing'],flush=True)
if __name__=='__main__':gain()
