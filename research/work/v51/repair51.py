"""Choose unresolved high-value siblings, descend into the cheapest missing moves, then re-issue the original parents."""
from seal51 import *
from and50 import Waves
from branches51 import Rich
def analyze(f,labels,positions,credit):
    with tempfile.TemporaryDirectory(dir=HOME51) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Waves(f,u,[str(HOME51/s) for s in labels]);todo={};solved={}
            for p in positions:
                key=rt(p)
                if key in f.trees or key in credit:continue
                pending=w.expand(p)
                if not pending:
                    claim=u.issue(p,u.lookup(p))
                    credit[key]=claim;solved[p.hex()]=claim['nodes']
                    f.trees[key]=u.lookup(p)
                else:
                    todo[p]=[q for q in pending if len(q)<34]
            print('ANALYSIS',len(todo),sum(map(len,todo.values())),len(solved),len(credit),flush=True)
            return todo
        finally:u.close()
def receipt(credit,name):
    guard();folder=HOME51/name;folder.mkdir(exist_ok=True)
    plan=dict(tasks=[],profile=ident8(),method='exact sibling recombination');counts=Counter()
    for claim in credit.values():
        p=bytes(claim['graph']['path']);h=p.hex()
        plan['tasks'].append(h)
        doc=dict(path=h,profile=ident8(),closed=True,proofs=[claim],counts={},gaps=[],seconds=0)
        blob=gzip.compress(js(doc).encode(),mtime=0)
        (folder/(h+'.json.gz')).write_bytes(blob)
        counts.update(tasks=1,solved=1,certificates=1,nodes=claim['nodes'])
    atomic(folder/'plan.json',plan);atomic(folder/'summary.json',dict(stats=counts,complete=True))
def run():
    guard();prefer();f=fast51()
    labels=[s for s in read(HOME51/'family.json')['labels'] if int(s.split('-')[1])<3]
    require('family-2-3' in labels,'not ready')
    apply(f,labels)
    tried={rt(bytes.fromhex(h)) for s in labels for h in read(HOME51/s/'plan.json')['tasks']}
    priorities={};positions=[]
    for g in impacts(f):
        for ix,h in enumerate(g['paths']):
            p=bytes.fromhex(h)
            if rt(p) in tried:
                positions.append(p);priorities[p]=g['single'][ix]*3+g['gain']/len(g['paths'])+.2*g['links']
    positions.sort(key=lambda p:(-priorities[p],-len(p),p))
    waves50.live=set();guide50.library=Rich(f.trees);credit={};start=len(labels)
    for r in range(4):
        todo=analyze(f,labels,positions,credit);paths={};covered=[]
        # A successful child from an independent search may be reused. No
        # radius-based match ever counts as a certificate.
        for p in sorted(todo,key=lambda x:(-(priorities[x]+.05)/(1+len(todo[x])),len(todo[x]),-len(x),x)):
            pending=todo[p]
            if not pending or len(pending)>12:continue
            if r and any(rt(q) in tried for q in pending):continue
            if len(paths)+len(pending)>80:continue
            for q in pending:paths.setdefault(rt(q),q)
            covered.append(p.hex())
        atomic(HOME51/f'repair-pass{r}.json',dict(profile=ident8(),labels=labels,
             covered=covered,todo={k.hex():[q.hex() for q in v] for k,v in todo.items()},credit=[bytes(d['graph']['path']).hex() for d in credit.values()]))
        if r==3 or not paths:break
        name='repair-'+str(r)
        runbatch(f,name,list(paths.values()),[18,13,15][r],[3200,2300,2850][r],10,True)
        labels.append(name);tried.update(paths)
    receipt(credit,'joins')
    atomic(HOME51/'repair.json',dict(profile=ident8(),prior=labels[:start],labels=labels[start:]+['joins'],issued=len(credit)))
    print('END',len(credit),flush=True)
if __name__=='__main__':run()
