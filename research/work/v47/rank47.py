"""Analyze already frozen width-four responses in the complete end-10 checkpoint.
Do not promote a policy here. A new joined witness needs a fresh rank and rule replay."""
from probe47 import *
from index45 import IndexedGraph,corekey
from collections import defaultdict,Counter
import sqlite3
END=OUT/'end-10'
def frozen10(h):
    f='width-v21/'+h+'-progress.json';base=END/'checkpoint'
    require(read(base/'hashes.json')[f]==sha((base/f).read_bytes()).hex(),'snapshot')
    return read(base/f)
def connect():
    db=sqlite3.connect((END/'graph.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
    return db
def black(p,b):
    x,y=p.split(b'\xff');return bytes(sorted(x+bytes([b])))+b'\xff'+y
def white(a,w):
    x,y=a.split(b'\xff');return x+b'\xff'+bytes(sorted(y+bytes([w])))
def cached(db,orders):
    good={};chosen={};valid=0;profile=corekey()
    for d,k,blob,kind,n in db.execute("""select w.id,p.board,w.data,w.kind,w.size from witness w
        join position p on p.id=w.pos where profile=? and verified=1 order by length(p.board) desc,w.size""",(profile,)):
        v=json.loads(blob)
        require(sha(profile+sha(k)+blob)==d,'snapshot witness')
        if kind=='and':
            if orders.get(black(k,v['black']),[])[:4]!=v['order']:continue
            if any(good.get(bytes.fromhex(x))!=white(black(k,v['black']),int(w)) for w,x in v['children'].items()):continue
        elif kind not in ('vcf','terminal'):continue
        good[d]=k
        chosen.setdefault(k,(n,d.hex()));valid+=1
    return chosen
def analyze(h,emit=False):
    root=bytes.fromhex(h);pins=V.proof_pins(True);snap=frozen10(h)
    orders={bytes.fromhex(k):v[:4] for k,v in snap['ranks'].items() if len(v)>=4}
    db=connect()
    try:prior=cached(db,orders)
    finally:db.close()
    # Invert one legal black move at a time. Intersect with the reachable level below.
    by=defaultdict(list)
    for a,ws in orders.items():
        if len(a)<4 or len(a)>34:continue
        by[len(a)-2].append((a,ws))
    paths={board(root):root};known=dict(prior);options=defaultdict(list)
    hits=Counter()
    for level in range(2,34,2):
        for a,ws in by[level]:
            kids=[white(a,w) for w in ws]
            for i,b in enumerate(a[:level//2+1]):
                k=a[:i]+a[i+1:]
                if k not in paths or k in prior:continue
                q=paths[k]
                if (k in pins and pins[k][0]!=b) or not V.in_area(b,q):continue
                options[k].append((b,ws,kids))
                t=q+bytes([b])
                for w,c in zip(ws,kids):
                    if c not in paths:paths[c]=t+bytes([w])
    joined={};cost={}
    for k in sorted(paths,key=len,reverse=True):
        if k in prior:cost[k]=0;continue
        choice=None;price=10**8
        for b,ws,kids in options[k]:
            open_count=sum(w not in known for w in kids);hits[open_count]+=1
            amt=sum(cost[c] for c in kids)
            if amt<price:price=amt;choice=(b,ws,kids)
            if not open_count:
                n=1+sum(known[w][0] for w in kids)
                if k not in known or known[k][0]>n:
                    known[k]=(n,bytes([b]).hex());joined[k]=(b,ws,kids)
        cost[k]=price if choice else 1
    eligible={board(root)};front=[];candidates=[]
    for k in sorted(paths,key=len):
        if k not in eligible:continue
        if k in prior:continue
        if k in joined:
            candidates.append(k);continue
        for b,ws,kids in options[k]:
            gaps=[c for c in kids if c not in known]
            if len(gaps)==1:
                c=gaps[0]
                front.append((k,b,ws[kids.index(c)],c))
            eligible.update(kids)
    stats=dict(orders=len(orders),paths=len(paths),known=sum(k in prior for k in paths),available=len(eligible),or_nodes=len(options),
        direct=len(joined),roots=len(candidates),children=dict(hits),singles=len(front),best=cost[board(root)])
    if emit:
        obj=dict(tag=h,stats=stats,attach=[dict(path=seq(paths[k]),nodes=known[k][0]) for k in candidates],
                 single=[dict(after=seq(paths[k]+bytes([b])),missing=co(w),cost=cost[c]) for k,b,w,c in front])
        atomic(HOME47/('scan-'+h+'.json'),obj)
        print(h,stats,flush=True)
    return dict(stats=stats,prior=prior,paths=paths,joined=joined,roots=candidates,front=front,options=options,cost=cost,orders=orders)
if __name__=='__main__':
    ready()
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.starmap(analyze,[(h,True) for h in ROOTS])

