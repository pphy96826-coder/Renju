"""Eight held-out examples from the next frontier."""
from quiet78.bench import *
from quiet78 import search

def worker(job):
    q,mode,cap=job
    now=time.perf_counter()
    x,s=search(q,prep=2,width=4,cap=cap,mode=mode,replay=350000)
    s['ms']=round(1000*(time.perf_counter()-now))
    return q.hex(),x,s
if __name__=='__main__':
    mode,cap,n=map(int,sys.argv[1:4])
    doc=read(OUT/'s23.json.gz')
    qlist=[]
    for prefix in ('H8 G9 G7 F6 I7','H8 H9 I9 J10 J8'):
        p=bytes(map(pt,prefix.split()))
        qs=[bytes.fromhex(h)for h in doc['frontier']if len(h)==12 and h.startswith(p.hex())]
        for i in (0,len(qs)//3,len(qs)*2//3,len(qs)-1):qlist.append(qs[i])
    with mp.get_context('fork').Pool(n)as pool:
        rows=[]
        for h,t,s in pool.imap_unordered(worker,[(q,mode,cap)for q in qlist]):
            print(seq(bytes.fromhex(h)),bool(t),cell(s['first']),s['refute'],s['ticks'],s['ms'],s['estimate'],flush=True)
            rows.append([h,t,s['ticks']])
        dump(HERE/'quiet78'/f'holdout-{mode}-{cap}.json.gz',rows)
