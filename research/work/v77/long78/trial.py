from try78 import *
from long78 import raw as extended
def go(x):
    q,d,mode,cap,prep,lock=x
    t,r=extended(q,d,cap,mode=mode,prep=prep,width=8,quiet=7,lock=lock,replay=750000)
    return q.hex(), t if t and guard(q,t)else None,r['ticks']
def run(doc,n,tag):
    direct=ordered(doc)
    s=shortlist(doc,1)
    for q in direct:s[canon(q)[0]]=q
    s={k:q for k,q in s.items() if 6<=len(q)<=14}
    print('START',len(s),flush=True)
    times=time.monotonic();out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for d,c,m,p in [(21,620000,1,1),(23,1300000,0,2),(29,1750000,5,2)]:
            hit=0
            for h,t,ticks in pool.imap_unordered(go,[(q,d,m,c,p,-1)for q in s.values()]):
                if t:out.append([h,t,ticks]);s.pop(canon(bytes.fromhex(h))[0]);hit+=1
            print('depth',d,hit,'remaining',len(s),time.monotonic()-times,flush=True)
            dump(OUT/(tag+'.json.gz'),out)
if __name__=='__main__':run(report(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
