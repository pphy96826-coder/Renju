"""Rank and search donor moves on still-uncovered physical prefixes."""
from library79 import *
from long78 import raw
from seven import query
from cohort78 import probe
def scan(job):
    q,ranking=job;ans=[]
    for lock,depth,cap,mode,prep in [(-1,19,390000,9,2),(-1,25,850000,11,3)]+[(b,25,850000,9,3)for b in ranking[:2]]:
        t,r=raw(q,min(depth,35-len(q)),cap,lock=lock,width=9,mode=mode,prep=prep,quiet=8,replay=2000000)
        if t and guard(q,t):return q.hex(),t,lock
    return q.hex(),None,None
def check(q):
    a,z=probe(q)
    if not z:return a.hex(),None
    return a.hex(),z
def launch():
    start=time.monotonic()
    d=unresolved()
    m=json.loads(gzip.decompress((WORK/'library.json.gz').read_bytes()))
    targets={key(g):g for vs in d.values()for g in vs if g.hex()not in m['tactics']}
    jobs=[];actions={}
    for q in targets.values():jobs.append((q,[b for b,s in m['ratings'][q.hex()]]))
    for q,vs in d.items():
        old=set(g[4] for g in vs)
        bs=[b for b,s in m['ratings'][q.hex()]if b not in old]
        for b in list(dict.fromkeys(bs[:3]+[pt(v)for v in ('J6','G9','H7','I8')])) :
            if b not in q and b not in old:actions[key(q),b]=q+bytes([b])
    print('queries',len(jobs),len(actions),flush=True)
    with mp.get_context('fork').Pool(108)as pool:
        allprobes={};solved={}
        for h,z in pool.imap_unordered(check,actions.values()):
            if z and z['misses']<16:allprobes[h]=z
        tr.write(WORK/'probes.json.gz',allprobes)
        print('probe',len(allprobes),Counter(z['misses']for z in allprobes.values()),round(time.monotonic()-start,2),flush=True)
        for h,t,l in pool.imap_unordered(scan,jobs):
            if t:solved[h]=[t,l]
        tr.write(WORK/'scouts.json.gz',solved)
        print('scout',len(solved),Counter(t[-1][1]for t,l in solved.values()),round(time.monotonic()-start,2),flush=True)
if __name__=='__main__':launch()
