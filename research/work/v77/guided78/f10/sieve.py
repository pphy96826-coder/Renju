from target import *
from explore import probes
from validate import check

def test(q):
    b=-1;steps=0
    for d,cap,s in [(17,90000,9),(19,220000,12)]:
        t,c=query(q,d,cap,s);steps+=c
        if t:return q.hex(),t,steps
    t,c=solve(q,d=21,cap=150000,mode=1,prep=1,width=6);steps+=c['ticks']
    return q.hex(),t,steps
def sieve(pool,rows,name):
    paths=[];by={}
    for z,bs in rows:
        q=p(z)
        for b in pos(bs):
            a=q+bytes([b]);m=reply_mask(a)
            if m is None:continue
            l=probes(a,list(bits(m)))
            by[a]=l;paths.extend(a+bytes([w]) for w in l)
    results=[];failed=defaultdict(list)
    t=time.monotonic()
    print(len(paths),'paths',flush=True)
    for i,row in enumerate(pool.imap_unordered(test,paths),1):
        results.append(row)
        if not row[1]:
            q=bytes.fromhex(row[0]);failed[q[:-1]].append(q[-1])
        if i%30==0:print(i,round(time.monotonic()-t,1),flush=True)
    dump(D/(name+'.json.gz'),results)
    for a in by:print(seq(a[3:]),len(by[a]),len(failed[a]),seq(sorted(failed[a])))
if __name__=='__main__':
    with mp.get_context('fork').Pool(3)as pool:sieve(pool,[('J9 H6 I7','H7 I8 H9 G7 G8'),('J9 H6 K8','I7 H7 I10 K9 H9')],'sevens')
