from long78.trial import *
from guided78 import lookup
def run_extra(name,n,tag):
    doc=report(name)
    prior={canon(q)[0]for q in shortlist(report('b780'),1).values()}
    a=shortlist(doc,3)
    keys0=set().union(*dependencies(doc).values())
    a={k:q for k,q in a.items()if k not in prior and 6<=len(q)<=14}
    print('plan',name,len(a),Counter(map(group,a.values())),flush=True)
    cands=dict(a);out=[];start=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        for d,c,m,p in [(21,420000,1,1),(23,720000,1,2)]:
            rows=[(q,d,m,c,p,-1)for q in cands.values()]
            for h,t,ticks in pool.imap_unordered(go,rows):
                if t:out.append([h,t,ticks]);cands.pop(canon(bytes.fromhex(h))[0])
            print('depth',d,'solved',len(out),len(cands),time.monotonic()-start,flush=True)
            dump(OUT/(tag+'.json.gz'),out)
if __name__=='__main__':run_extra(sys.argv[1],int(sys.argv[2]),sys.argv[3])
