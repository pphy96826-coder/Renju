"""Replay recorded, identical attempts by tick budget. Never estimate wall time from ticks."""
from order import *
import random,statistics
from agenda import Agenda
def dependencies(doc):
    opts=defaultdict(list)
    for h,ws in doc['gaps'].items():
        a=bytes.fromhex(h);opts[colored(a[:-1])].append((a,ws))
    def walk(q):
        if q.hex()in doc['frontier']:return {canon(q)[0]}
        if 'plan'in doc:
            h=doc['plan'][colored(q).hex()];a=bytes.fromhex(h);ws=doc['gaps'][h]
        else:a,ws=min(opts[colored(q)],key=lambda z:len(z[1]))
        return set().union(*(walk(a+bytes([w]))for w in ws))
    return {p+bytes([w]):walk(p+bytes([w]))for p in ROOTS.values()for w in doc['left'].get(p.hex(),[])}
def verify_task(row):
    h,t,*_=row
    if t:
        q=bytes.fromhex(h)
        need(guard(q,t),'pin')
        verify(q,token(q,t),19,must(q))
    return int(bool(t))
def replay(data='s2',run='patchb'):
    doc=report(data);tasks=ordered(doc)
    ids=[canon(q)[0]for q in tasks];need(len(set(ids))==len(ids),'distinct')
    dep=dependencies(doc)
    rows=report(run)
    stats={canon(bytes.fromhex(h))[0]:(ticks,bool(t))for h,t,ticks,*_ in rows}
    need(set(stats)<=set(ids)==set.union(*dep.values()) and len(stats)==len(rows),'batch IDs')
    ids=[k for k in ids if k in stats]
    with mp.get_context('fork').Pool(int(os.getenv('REPLAY_JOBS',4))) as pool:
        print('replayed',sum(pool.imap_unordered(verify_task,rows,chunksize=1)),flush=True)
    total=sum(t for t,ok in stats.values())
    pct=[10,25,50,75,100]
    def measure(order):
        n=0;mark={}
        for k in order:
            ticks,won=stats[k];n+=ticks;mark[k]=n if won else 10**16
        when=[max(mark.get(k,10**16) for k in vals)for vals in dep.values()]
        return [sum(100*v<=total*p for v in when)for p in pct]
    incidence=defaultdict(set)
    for q,keys in dep.items():
        for k in keys:incidence[k].add(q)
    def greedy(power):
        left={q:len(keys)for q,keys in dep.items()};active=set(ids);order=[]
        while active:
            def val(k):
                return (sum(1/left[q]**power for q in incidence[k]),len(incidence[k]),len(k),k)
            k=max(active,key=val)
            for q in incidence[k]:left[q]-=1
            order.append(k);active.remove(k)
        return order
    order1=sorted(ids,key=lambda k:(-len(k),k))
    order2=sorted(ids,key=lambda k:(len(k),k))
    easy=sorted(dep,key=lambda q:(len(dep[q]),q))
    results={'shallow':measure(order2),'deep':measure(order1),'by_branch':measure(list(dict.fromkeys(k for q in easy for k in sorted(dep[q]) if k in stats))),'shared':measure(sorted(ids,key=lambda k:(-len(incidence[k]),k))),'ranked':measure(ids),'cascade':measure(greedy(2))}
    queue=Agenda(dep,ids);order=[]
    while queue.pending:
        k=queue.next();order.append(k);queue.observe(k,stats[k][1])
    results['on_result']=measure(order)
    rng=random.Random(77)
    results['random_mean']=[round(statistics.mean(vals),2)for vals in zip(*(measure(rng.sample(ids,len(ids)))for i in range(512)))]
    out=dict(count=len(ids),wins=sum(w for c,w in stats.values()),white4=len(dep),ticks=total,percent=pct,closures=results)
    print(json.dumps(out));dump(OUT/('bench-'+data+'.json'),out)
if __name__=='__main__':replay(*sys.argv[1:])
