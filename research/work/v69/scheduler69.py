"""Compare the cost of an earlier alternative against finishing deep surviving groups."""
from force69 import *
def loop(data,limit):
    f,src,prior,t,main,deep=data
    n=0;records=[];history={};best=7;idle=0
    while True:
        safe69();jobs={};options=[];closed=[]
        with local() as u:
            s=Solver(f,u,src)
            for p,old,os in main:
                terms=s.expand(p)
                if not terms:
                    closed.append(p.hex());continue
                good=[q for k,q in terms.items() if k not in prior and not tactic.exclude(q) and len(q)<34]
                options.append((len(terms)+20*(len(terms)-len(good)),len(p),p,good))
            for p,old,os in sorted(deep,key=lambda x:-len(x[0])):
                if p[:6].hex() in closed:continue
                ts=s.expand(p)
                if not ts:continue
                good=[q for k,q in ts.items() if k not in prior and not tactic.exclude(q) and len(q)<34]
                options.append((len(ts)+20*(len(ts)-len(good))-.45,len(p),p,good))
            f.trees.update(u.memo)
        missing=7-len(closed)
        idle=0 if missing<best else idle+1;best=min(best,missing)
        rows=[]
        for cost,depth,p,qs in sorted(options):
            z=[q for q in qs if rt(q) not in jobs and rt(q) not in f.trees]
            if not z or len(jobs)+len(z)>48 or cost>=100:continue
            rows.append([p.hex(),cost,len(z)])
            for q in z:jobs[rt(q)]=q
        print('ROUND',n,'solved',closed,'needs',rows,flush=True)
        records.append(dict(closed=closed,selected=rows))
        atomic(D69/'waves.json',dict(base=BASE68,records=records))
        if n>=limit or not jobs or missing==0 or idle>=3:break
        play69(f,src,prior,'run'+str(n),list(jobs.values()),14,12);n+=1
    print('END WAVE',n,flush=True)
if __name__=='__main__':loop(prepare69(),int(sys.argv[1]))
