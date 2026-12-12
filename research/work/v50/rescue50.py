"""Preserve all confirmed recoveries. No failed transfer can disable regular search."""
from waves50 import *
def wave_labels():
    return [f'relay-{j}' for j in range(len(read(U/'waves.json')['waves']))]
def cross_labels():
    return ['order-'+b+'-'+str(j) for b in ('s0','w0','w1','s1') for j in (0,1)]
def load50(f,names):
    # Only solved graphs are loaded. Their unsuccessful alternative moves are
    # not sent to the regular engine as mandatory hints.
    _,credit=consume(f,names)
    print('INDEX',names,credit,flush=True)
def rescue():
    checks();prefer();f=faster()
    prev(wave_labels()+cross_labels())
    labels=AB+wave_labels()+cross_labels()
    load50(f,labels)
    rows=read(U/'transfer.json')['rows'];jobs=[]
    for x in rows:
        p=bytes.fromhex(x['q'])
        if rt(p) not in f.trees:jobs.append(x)
    # All misses remain schedulable. For this batch prefer positions whose
    # resolution closes parents. Use frozen White rank to order peers.
    jobs.sort(key=lambda x:(-x['closure'],x['tried'],-len(x['q']),x['r'],x['q']))
    chosen=jobs[:144]
    snap=dict(profile=ident8(),labels=labels,remaining=[x['q'] for x in jobs],selected=len(chosen))
    if (U/'rescue.json').exists():require(read(U/'rescue.json')==snap,'queue changed')
    else:atomic(U/'rescue.json',snap)
    print('RESCUE',len(jobs),len(chosen),Counter(x['closure'] for x in chosen),flush=True)
    work(f,'regular',[bytes.fromhex(x['q']) for x in chosen],{},12,1600,14)
if __name__=='__main__':rescue()
