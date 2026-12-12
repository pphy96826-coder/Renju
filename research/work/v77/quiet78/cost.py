from quiet78.bench import *
from quiet78 import raw
def one(z):
    q,b,prep,cap,mode,quiet,replay=z
    t=time.perf_counter()
    x,s=raw(q,cap=cap,lock=b,mode=mode,prep=prep,quiet=quiet,replay=replay)
    s['ms']=round((time.perf_counter()-t)*1e3)
    return q.hex(),x,s,b,replay
if __name__=='__main__':
    prep,cap,mode,quiet,n=map(int,sys.argv[1:6])
    tasks=[]
    for i,q in enumerate(sample()):
        if i in (4,):bs='I8 G8'
        else:continue
        for b in map(pt,bs.split()):
            for replay in (60000,120000,180000,240000,300000,400000):
                tasks.append((q,b,prep,cap,mode,quiet,replay))
    with mp.get_context('fork').Pool(n)as pool:
        rows=[]
        for h,x,s,b,r in pool.imap_unordered(one,tasks):
            print(seq(bytes.fromhex(h)),cell(b),r,bool(x),s['estimate'],s['ms'],s['ticks'],s['refute'],s['rejected'],flush=True)
            rows.append([h,x,s,b,r])
        dump(HERE/'quiet78'/('cost-'+'-'.join(sys.argv[1:5])+'.json.gz'),rows)
