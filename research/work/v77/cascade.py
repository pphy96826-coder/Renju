from priority import *
from benchmark import dependencies
def queue(doc,limit=10):
    deps=dependencies(doc);inv=defaultdict(set);pos={};far=set()
    for q,v in deps.items():
        for k in v:inv[k].add(q)
    for h,paths in doc['frontier'].items():
        q=bytes.fromhex(h);k=canon(q)[0]
        if any(not path or path[-1]<=limit for path in paths):pos[k]=q
        else:far.add(k)
    # Defer wide sibling groups to try another earlier Black action as a unit.
    active=set(pos);order=[];left={q:len(keys)for q,keys in deps.items()}
    def val(k):return (sum(1/left[q]**2 for q in inv[k]),len(inv[k]),len(k),k)
    while active:
        k=max(active,key=val)
        order.append(pos[k]);active.remove(k)
        for q in inv[k]:left[q]-=1
    return order
def boost(q):
    cost=0
    if len(q)<=8:
        t,c=query(q,19,540000,13,must(q))
        cost+=c
        if t and guard(q,t):return q.hex(),t,cost,'direct'
    for s,cap,width in [(8,520000,4),(42,1850000,6)]:
        t,z=raw(q,19,cap,s,width=width);cost+=z['ticks']
        if t and guard(q,t):return q.hex(),t,cost,'prep'
        if z['attempts']<2 and z['ticks']<100 and not z['cutoff']:break
    return q.hex(),None,cost,[z['first'],z['refute']]
def progress(n,name,qs):
    start=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        out=list(pool.imap_unordered(boost,qs))
    print('attempts',len(out),sum(bool(r[1])for r in out),sum(r[2]for r in out),time.monotonic()-start,flush=True)
    dump(OUT/('patch'+name+'.json.gz'),out)
if __name__=='__main__':
    doc=report(sys.argv[1]);qs=queue(doc)
    progress(int(sys.argv[2]),sys.argv[3],qs)
