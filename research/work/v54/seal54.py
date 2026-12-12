"""Seal a boundary-only update or a strict positive merge without changing a single Black choice."""
from base54 import *
from seal51 import edges
def commit(f,dest,labels):
    guard54();where=HOME54/dest;where.mkdir(exist_ok=True)
    require(not (where/'index.json').exists() and not (where/'delta.json').exists(),'already sealed')
    base={k:f.ready[k] for k in f.maximal};old=set(f.ready)
    previous={rt(p):p for p in f.frontier()}
    solved=apply(f,[str(HOME54/n) for n in labels])
    require(solved and set(old)<=set(f.ready) and not f.bypassed,'no new claims or coverage lost')
    left={rt(p) for p in f.frontier()}
    require(left==set(previous)-set(solved),'moved obligation')
    stage=[];offset=None;switches={};attached=[];promoted={};bypass=set()
    extra=supplements(f,where/'extra.json')
    report=report8(f);atomic(where/'pressure.json',report);atomic(where/'parent-paths.json',[f.paths[k].hex() for k in f.ready])
    atomic(where/'next.json',dict(profile=ident8(),groups=impacts(f)))
    cover=cover_actual(f);atomic(where/'coverage.json',cover)
    edges(f,where)
    carried=[];changed=[];profile=bytes.fromhex(ident8())
    for k in f.maximal:
        p=f.paths[k]
        if k in base and V.plan_json(p,base[k])==V.plan_json(p,f.ready[k]):
            g=V.plan_json(p,base[k]);carried.append(validate8(g,required(V,g),profile,35).hex())
        else:changed.append(k)
    require(len(set(carried))==len(carried) and (changed or solved),'bad delta')
    m=dict(profile=ident8(),previous=HASH53,parents=len(f.ready),open=len(f.gaps),roots=len(f.maximal),
       missing=len(left),bypassed=len(f.bypassed),labels=labels,reused=carried,new=len(changed),extra=extra,
       closed=sorted(previous[k].hex() for k in solved),replaced=sorted(previous[k].hex() for k in bypass),
       offset=offset,alternatives=promoted,stage=stage,switches=switches,attached=attached,all4=sorted(seq(f.paths[k]) for k in f.ready if len(f.paths[k])==4))
    print('PROMOTE',len(changed),len(carried),len(f.ready),len(f.gaps),len(left),flush=True)
    f.maximal=changed;publish(f,where,max(1,min(12,len(changed))),balanced=True)
    atomic(where/'delta.json',m);print('SEALED',dest,m['missing'],flush=True)

def run():
    f=restore54();labels=['joint-issued']
    x=read(HOME54/'joint.json');require(x['base']==HASH53 and x['labels']==labels,'stale')
    if 'focus' in sys.argv:
        extra=read(HOME54/'focus.json')
        require(extra['base']==HASH53,'focus history')
        labels+=extra['labels']
    commit(f,'result',labels)
    atomic(HOME54/'sealed-result.json',dict(release='result',base=HASH53,sha256=sha((HOME54/'result/delta.json').read_bytes()).hex()))
if __name__=='__main__':run()
