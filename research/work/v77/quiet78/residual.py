"""Try widening only where the earlier deployment left a gap."""
from quiet78.bench import *
from quiet78 import search
def worker(job):
    q,mode,cap,skip,prep=job
    now=time.perf_counter()
    x,s=search(q,prep=prep,width=7,skip=skip,cap=cap,mode=mode,quiet=7,replay=400000)
    s['ms']=round(1000*(time.perf_counter()-now))
    return q.hex(),x,s
if __name__=='__main__':
    mode,cap,n,skip,prep=map(int,sys.argv[1:6])
    doc=read(OUT/'q780.json.gz')
    qlist=[]
    for prefix,ws in [('H8 G9 G7 F6 I7','E9 F9 F4 H5 G5'),('H8 H9 I9 G7 I7','J6 K7 I5 I11')]:
        for w in ws.split():
            q=bytes(map(pt,(prefix+' '+w).split()))
            if q.hex() in doc['frontier']:qlist.append(q)
    with mp.get_context('fork').Pool(n)as pool:
        rows=[]
        for h,t,s in pool.imap_unordered(worker,[(q,mode,cap,skip,prep)for q in qlist]):
            print(seq(bytes.fromhex(h)),bool(t),cell(s['first']),s['refute'],s['attempts'],s['ticks'],s['ms'],s['estimate'],flush=True)
            rows.append([h,t,s['ticks']])
        dump(HERE/'quiet78'/f'residual-{mode}-{cap}-{skip}-{prep}.json.gz',rows)
