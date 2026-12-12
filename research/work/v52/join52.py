"""Join positive fragments at exact boards; prioritize clearing whole attack continuations."""
from ladder52 import *
from and50 import Waves
import repair51
def routes():
    h=read(HOME52/'ten.json')
    require(h['base']==BASE and len(h['labels'])==4,'partial')
    return h['labels']
def expand(f,labels,positions,proofs,ignored):
    with tempfile.TemporaryDirectory(dir=HOME52) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Waves(f,u,labels);todo={};c=Counter()
            for p in positions:
                k=rt(p)
                if k in ignored or k in proofs:continue
                if k not in f.trees and k not in w.actions:continue
                pending=w.expand(p)
                if pending:
                    if max(map(len,pending))<34:todo[p]=pending
                else:
                    t=u.lookup(p);claim=u.issue(p,t)
                    proofs[k]=claim;f.trees[k]=t;c[len(p)]+=1
            print('ANALYSIS',len(todo),sum(map(len,todo.values())),dict(c),len(proofs),flush=True)
            return todo
        finally:u.close()
def plan(f):
    tasks=[];weights={}
    for group in impacts(f):
        for i,h in enumerate(group['paths']):
            p=bytes.fromhex(h)
            if len(p)<10:continue
            tasks.append(p)
            weights[p]=1+group['single'][i]*1.6+group['gain']/len(group['paths'])+.11*group['links']+.1*max(0,len(p)-10)
    tasks.sort(key=lambda q:(-len(q),-weights[q],q))
    return tasks,weights
def run():
    f=search52();sources=routes();tasks,weights=plan(f)
    ignored=set(apply(f,[str(HOME52/name) for name in sources]))
    grow(f);guide50.library=Rich(f.trees)
    labels=['../solver-v51/'+s for s in read(M/'delta.json')['labels']]+['../solver-v52/'+s for s in sources]
    tried={rt(bytes.fromhex(h)) for s in labels for h in read(U/s/'plan.json')['tasks']}
    proofs={};worksets=[];repair51.HOME51=HOME52
    batches=[(15,2600,96),(13,2300,86),(16,3150,80),(14,2520,72),(17,3450,58)]
    for i in range(len(batches)+1):
        guard52();todo=expand(f,labels,tasks,proofs,ignored)
        repair51.receipt(proofs,'joins'+str(i))
        atomic(HOME52/('repair'+str(i)+'.json'),dict(base=BASE,profile=ident8(),inputs=sources,labels=worksets+['joins'+str(i)],issued=len(proofs),todo={p.hex():[q.hex() for q in qs] for p,qs in todo.items()}))
        if i==len(batches):break
        sec,ms,cap=batches[i];jobs={};attempt=[]
        for p,branch in sorted(todo.items(),key=lambda it:(-weights[it[0]]/len(it[1]),len(it[1]),it[0])):
            if any(rt(q) in tried for q in branch) or len(branch)>14 or len(jobs)+len(branch)>cap:continue
            for q in branch:jobs.setdefault(rt(q),q)
            attempt.append(p.hex())
        if not jobs:break
        name='fill-'+str(i);print('COVER',len(attempt),len(jobs),flush=True)
        runbatch(f,str(HOME52/name),list(jobs.values()),sec,ms,10,True)
        tried.update(jobs);labels.append('../solver-v52/'+name);worksets.append(name)
    print('END JOIN',i,len(proofs),flush=True)
if __name__=='__main__':run()

