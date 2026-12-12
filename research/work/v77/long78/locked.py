from long78.trial import *
from guided78 import lookup
def search(job):
    q,b,dep,mode,cap,p=job
    t,r=extended(q,min(dep,35-len(q)),cap,mode=mode,prep=p,width=9,quiet=8,lock=b,replay=8000000)
    return q.hex(),t if t and guard(q,t)else None,r
def main(name,tag,n):
    d=report(name);start=time.monotonic()
    near=shortlist(d,2);tip=set().union(*dependencies(d).values()); qs={}
    for k,q in near.items():
        if 6<=len(q)<=16 and (len(q)<=8 or k in tip):qs[k]=q
    for h,ws in d['gaps'].items():
        a=bytes.fromhex(h)
        if len(a)==5 and a[:-1]in dependencies(d) and (len(ws)<=3 or must(a[:-1])>=0):
            for w in ws:
                q=a+bytes([w]);qs[canon(q)[0]]=q
    ranks={}
    for name in ['ranks78','ranks78b','ranks78c']:ranks.update(report(name))
    print('qs',len(qs),flush=True)
    out=[];fails=[]
    with mp.get_context('fork').Pool(n)as pool:
        for stage in range(4):
            jobs=[]
            for k,q in qs.items():
                pri=list(dict.fromkeys([r[0]for r in ranks.get(q.hex(),[])]+lookup(q)+gate(q,5)))
                if must(q)>=0:pri=[must(q)]
                if stage==0:jobs.append((q,-1,25,11,1300000,3))
                if stage==1 and pri:jobs.append((q,pri[0],25,9,2000000,3))
                if stage==2 and len(pri)>1 and (len(q)<=8 or k in tip):jobs.append((q,pri[1],27,1,2000000,2))
                if stage==3 and len(q)<=8:jobs.append((q,-1,29,7,2900000,3))
            for h,t,r in pool.imap_unordered(search,jobs):
                if t:out.append([h,t,r['ticks']]);qs.pop(canon(bytes.fromhex(h))[0])
                else:fails.append((stage,h,r['first'],r['refute'],r['cutoff']))
            dump(OUT/(tag+'.json.gz'),out);dump(OUT/(tag+'f.json.gz'),fails)
            print(stage,len(jobs),len(out),Counter(group(bytes.fromhex(x[0]))for x in out),time.monotonic()-start,flush=True)
if __name__=='__main__':main(sys.argv[1],sys.argv[2],int(sys.argv[3]))
