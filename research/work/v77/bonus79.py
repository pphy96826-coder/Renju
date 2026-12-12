from library79 import *
from long78 import raw
from cohort78 import gate,start_worker,grades,value
def doit(job):
    q,b,d,mode,budget=job
    t,r=raw(q,min(35-len(q),d),budget,lock=b,width=10,mode=mode,prep=3,quiet=8,replay=2800000)
    return q.hex(),t if t and guard(q,t)else None
def main():
    remaining={key(q):q for vs in unresolved(OUT79).values()for q in vs}
    print('positions',len(remaining),flush=True)
    with mp.get_context('fork').Pool(22)as pool:
        ranks=dict(pool.imap_unordered(start_worker,[(q,4,1500,180000)for q in remaining.values()]))
    print('ranks',sum(bool(v)for v in ranks.values()),Counter(value(ranks,q)//500 for q in remaining.values()),flush=True)
    tr.write(WORK/'ranks.json.gz',ranks)
    wins={}
    with mp.get_context('fork').Pool(90)as pool:
        for i,m,d,budget in [(0,9,25,2200000),(1,9,25,2000000),(-1,7,29,3300000)]:
            jobs=[]
            for q in list(remaining.values()):
                bs=grades(ranks,q)or gate(q,6)
                if i>=0 and i>=len(bs):continue
                jobs.append((q,bs[i]if i>=0 else -1,d,m,budget))
            for h,t in pool.imap_unordered(doit,jobs):
                if t:wins[h]=t;remaining.pop(key(bytes.fromhex(h)))
            tr.write(WORK/'bonus.json.gz',wins)
            print(i,len(jobs),len(wins),len(remaining),flush=True)
if __name__=='__main__':main()
