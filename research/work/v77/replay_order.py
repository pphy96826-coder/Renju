"""Repeat both scheduling comparisons from the recorded work per attempt."""
from collections import defaultdict
import random,statistics,gzip,json
from pathlib import Path
from agenda import Agenda
base=Path(__file__).resolve().parent/'results'
def replay(data):
    doc=json.loads(gzip.decompress((base/('trace-'+data+'.json.gz')).read_bytes()))
    dep={bytes.fromhex(k):{bytes.fromhex(v)for v in keys} for k,keys in doc['deps'].items()}
    stats={bytes.fromhex(k):(cost,hit)for k,cost,hit in doc['jobs']}
    ids=list(stats)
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
    if out!=json.loads((base/('bench-'+data+'.json')).read_bytes()):raise ValueError('changed replay')
    print(data,len(ids),results['on_result'])
if __name__=='__main__':
    for group in ('s2','s4'):replay(group)
