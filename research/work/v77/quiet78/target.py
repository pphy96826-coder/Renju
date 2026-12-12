from quiet78.bench import *
from quiet78 import search
def one(z):
    q,b,prep,cap,mode,quiet=z
    t=time.perf_counter()
    x,s=search(q,cap=cap,lock=b,mode=mode,prep=prep,quiet=quiet)
    s['ms']=round((time.perf_counter()-t)*1e3)
    return q.hex(),x,s,b
if __name__=='__main__':
    prep,cap,mode,quiet,n=map(int,sys.argv[1:6])
    tasks=[]
    for i,q in enumerate(sample()):
        if i in (11,12,13):bs='G11 F10'
        elif i in (4,5,6):bs='I8 G8 F8'
        else:continue
        for b in map(pt,bs.split()):
            if b not in q:tasks.append((q,b,prep,cap,mode,quiet))
    with mp.get_context('fork').Pool(n)as pool:
        rows=[]
        for h,x,s,b in pool.imap_unordered(one,tasks):
            print(seq(bytes.fromhex(h)),cell(b),bool(x),s,flush=True)
            rows.append([h,x,s,b])
        dump(HERE/'quiet78'/('target-'+'-'.join(sys.argv[1:5])+'.json.gz'),rows)
