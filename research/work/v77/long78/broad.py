from long78.trial import *
from guided78 import lookup
def solve(d,n,tag):
    first=shortlist(d,3);near=set().union(*dependencies(d).values())
    keys={canon(q)[0]for q in shortlist(report('b782'),3).values()}
    qs={k:q for k,q in first.items() if 6<=len(q)<=16}
    out=[];start=time.monotonic()
    print('batch',len(qs),len(keys&qs.keys()),Counter(map(group,qs.values())),flush=True)
    with mp.get_context('fork').Pool(n)as pool:
        for j,(depth,cap,mode,prep) in enumerate([(21,570000,9,2),(23,900000,1,2),(25,1300000,9,3)]):
            jobs=[]
            for k,q in qs.items():
                if j==1 and k in keys:continue
                if j==2 and k not in near and group(q) in ('G9','H9') and len(q)>8:continue
                jobs.append((q,depth,mode,cap,prep,-1))
            for h,t,c in pool.imap_unordered(go,jobs):
                if t:
                    out.append([h,t,c]);qs.pop(canon(bytes.fromhex(h))[0])
            print(j,len(jobs),len(out),time.monotonic()-start,flush=True)
            dump(OUT/(tag+'.json.gz'),out)
if __name__=='__main__':solve(report(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
