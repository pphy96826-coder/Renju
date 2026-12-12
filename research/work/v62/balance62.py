"""Isolated fair-share extension. Canonicalize equal boards across multiple E5 origins."""
from engine62 import *
from choose62 import needed
DB=HOME62/'fair.sqlite'
def main():
    f=init()
    if not DB.exists():copy_db(DB62,DB)
    bind62(f,DB)
    with tempfile.TemporaryDirectory(dir=HOME62) as td:
        u=Local8(td);u.counts=Counter()
        try:
            a,attempts=warm(f)
            w=ParallelPlan.__new__(ParallelPlan);w.actions=a;w.tried=Counter();w.f=f;w.u=u;w.previous=Counter()
            w.solve=types.MethodType(prune,w);w.filtered=set();w.cache={};w.invalid=set();w.errors=Counter()
            old=plan55.supplements
            try:
                plan55.supplements=lambda x:require(f is x,'forest')
                for n in ('direct-61','exchange-61'):w.ingest(str(HOME61/n))
                for n in ['pair-0']+['wave-'+str(i) for i in range(5)]:w.ingest(str(HOME62/n))
            finally:plan55.supplements=old
            order=read(HOME62/'progress-5.json')['pair']
            for j in range(3):
                locked62()
                done={rt(bytes.fromhex(h)) for file in HOME62.glob('wave-*/plan.json') for h in read(file)['tasks']}
                freq=Counter();by={};buckets={}
                for h,row in order.items():
                    if not row.get('pending'):continue
                    left={}
                    for s in row['pending']:
                        q=bytes.fromhex(s);k=rt(q)
                        if k in done or w.u.lookup(q) or w.tried[k] or len(q)>32 or defense.exclude(q):continue
                        left[k]=q;freq[k]+=1;by[k]=q
                    buckets[h]=left
                active={}
                def prio(k):return (-freq[k],len(by[k]),by[k])
                lists=[sorted(left,key=prio) for h,left in sorted(buckets.items(),key=lambda x:(-bytes.fromhex(x[0])[9],len(x[1]),x[0])) if left and (j or bytes.fromhex(h)[9]==128)]
                for i in range(max(map(len,lists),default=0)):
                    for choices in lists:
                        if i<len(choices) and len(active)<(34 if not j else 28):
                            k=choices[i];active[k]=by[k]
                if not active:break
                name='fair-'+str(j);folder=HOME62/name;qs=list(active.values())
                print('BALANCE',name,len(qs),sum(freq[k]>1 for k in active),[(h[-10:],len(v)) for h,v in buckets.items()],flush=True)
                if not (folder/'summary.json').exists():
                    solve50.Adaptive=Focus;work(f,str(folder),qs,{},7,450,6)
                w.ingest(str(folder));w.filtered.clear()
                order=needed(w);proofs={}
                for h,d in order.items():
                    if not d.get('done'):continue
                    p=bytes.fromhex(h);proofs[h]=u.issue(p,u.lookup(p))
                atomic(HOME62/(name+'.json'),dict(base=HASH61,pair=order,issued=proofs))
                print('BACK',j,len(proofs),[len(v['miss']) for v in order.values() if 'miss' in v],flush=True)
            print('END BALANCE',flush=True)
        finally:u.close()
if __name__=='__main__':main()
