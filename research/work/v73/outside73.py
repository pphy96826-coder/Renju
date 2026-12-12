"""Extend a fixed graph by proving missing actual White replies independently."""
import sys,base64,hashlib,json,collections,multiprocessing as mp,time
from pathlib import Path
import short70 as m
from seal73 import checked,restore
def require(expr):
    if not expr:raise ValueError('outside coverage invariant')
def outside(w,a):
    for b in a:
        x=abs(w%15-b%15);y=abs(w//15-b//15)
        if max(x,y)<=3 or (max(x,y)==4 and (not x or not y or x==y)):return False
    return True
MASK=tuple(sum(1<<w for w in range(225) if not outside(w,[b])) for b in range(225))
def tasks(doc):
    work=[];total=0
    for idx,r in doc['rows'].items():
        a=bytes.fromhex(r['p']);require(len(a)%2 and len(a)==len(set(a)))
        which=base64.b64decode(r['which']);require(len(which)==226)
        region=0
        for b in a:region|=MASK[b]
        extra=[w for w in range(225) if not (region>>w)&1]
        total+=len(extra)
        miss=[w for w in extra if which[w]==255]
        require(len(miss)==r['outer_left'])
        work.extend((int(idx),a+bytes([w])) for w in miss)
    require(total==doc['stats']['outside'] and len(work)==total-doc['stats']['outside_verified'])
    return work
def tryone(item):
    i,q=item
    z=checked(q,mode=2,budget=100000)
    return [i,q[-1],z.get('token'),z['stats']['cutoff'],z.get('checked',{}).get('white',0)]
def run(source,target):
    raw=source.read_bytes();doc=json.loads(raw);qs=tasks(doc)
    start=time.monotonic()
    with mp.get_context('fork').Pool(5) as pool:
        rows=list(pool.imap(tryone,qs,chunksize=8))
    passed=[z for z in rows if z[2]]
    missing=collections.Counter(i for i,w,t,cutoff,count in rows if not t)
    stats=dict(base=doc['stats']['outside_verified'],total=doc['stats']['outside'],tested=len(qs),
               added=len(passed),verified=len(passed)+doc['stats']['outside_verified'],left=len(qs)-len(passed),
               cutoffs=sum(z[3] for z in rows),unresolved_nodes=len(missing),nodes=len(doc['rows']),
               worst_plies=collections.Counter(z[2]['d'] for z in passed),white=sum(z[4] for z in passed),
               seconds=round(time.monotonic()-start,3))
    print(stats,flush=True)
    target.write_bytes(m.encoded(dict(source=hashlib.sha256(raw).hexdigest(),root=doc['source'],version=m.VERSION,
                                       stats=stats,rows=rows)))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
