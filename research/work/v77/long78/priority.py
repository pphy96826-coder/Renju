from long78.trial import *
from guided78 import lookup
def main(name,tag,n):
    d=report(name);rk=report('ranks78b');rk0=report('ranks78')
    targets=shortlist(d,1)
    tips=set().union(*dependencies(d).values())
    jobs={k:q for k,q in targets.items()if len(q)<=20}
    print('jobs',len(jobs),Counter(map(group,jobs.values())),flush=True)
    start=time.monotonic();out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for turn in range(4):
            probes=[]
            for k,q in list(jobs.items()):
                pri=[]
                for r in [rk.get(q.hex(),[]),rk0.get(q.hex(),[])]:
                    pri.extend(x[0]for x in r)
                pri=list(dict.fromkeys(pri+lookup(q)+gate(q,6)))
                if must(q)>=0:pri=[must(q)]
                if turn==0:probes.append((q,23,9,900000,2,-1))
                elif turn==1:probes.append((q,25,1,1900000,3,-1))
                elif k in tips:
                    i=turn-2
                    if i<len(pri):probes.append((q,25,9,2100000,2,pri[i]))
            for h,t,c in pool.imap_unordered(go,probes):
                if t:out.append([h,t,c]);jobs.pop(canon(bytes.fromhex(h))[0])
            dump(OUT/(tag+'.json.gz'),out)
            print('wave',turn,len(probes),len(out),time.monotonic()-start,flush=True)
if __name__=='__main__':main(sys.argv[1],sys.argv[2],int(sys.argv[3]))
