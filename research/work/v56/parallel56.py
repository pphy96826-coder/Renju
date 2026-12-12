"""Issue a wave in parallel. Read frozen ranks in children, commit only the entire verified wave."""
from near56 import *

def issue_group(f,items,workers=8):
    # Caller has finished writing ranks. Fork read-only workers with no DB access.
    if not items:return {}
    supplements(f)
    seal51.book=f.rank
    jobs=sorted(items,key=lambda x:-len(V.plan_json(*x)['nodes']))
    require(len({rt(p) for p,_ in jobs})==len(jobs),'duplicate board')
    if workers==1:out=seal51.link_chunk(jobs)
    else:
        # LPT packing amortises referee startup. Each child starts a new referee.
        k=min(workers,len(jobs));bins=[[] for _ in range(k)];weights=[0]*k
        for p,t in jobs:
            j=weights.index(min(weights));bins[j].append((p,t))
            weights[j]+=len(V.plan_json(p,t)['nodes'])
        with mp.get_context('fork').Pool(k) as pool:
            out=[doc for group in pool.imap_unordered(seal51.link_chunk,bins,chunksize=1) for doc in group]
    bypath={bytes(x['graph']['path']):x for x in out}
    require(len(out)==len(items) and set(bypath)=={p for p,_ in items},'incomplete')
    return {rt(p):bypath[p] for p,_ in items}

class ParallelPlan(Plan):
    def examine(self):
        self.cache={};todo={};batch=[]
        for p in self.positions:
            k=rt(p)
            if k in self.claims:continue
            tail=self.solve(p)
            if tail:todo[p]=tail
            else:batch.append((p,self.u.lookup(p)))
        start=time.monotonic()
        if len(batch)<3:receipts={rt(p):self.u.issue(p,t) for p,t in batch}
        else:receipts=issue_group(self.f,batch,min(8,len(batch)))
        self.claims.update(receipts)
        print('PROMOTED',len(batch),len(self.claims),len(todo),round(time.monotonic()-start,3),flush=True)
        return todo

def paired():
    f=restore56()
    label='rush-issued3'
    source=[x['proofs'][0] for x in pack(str(HOME56/label))]
    require(len(source)==46,'cohort')
    source.sort(key=lambda x:-x['nodes'])
    report=[]
    with tempfile.TemporaryDirectory(dir=HOME56) as temp:
        u=Local8(temp);u.counts=Counter()
        try:
            for i in range(2):
                part=source[i::2];jobs=[(bytes(x['graph']['path']),V.from_json(x['graph'])) for x in part]
                for workers in ((1,8) if i==0 else (8,1)):
                    guard56()
                    start=time.monotonic()
                    if workers==1:claims={rt(p):u.issue(p,t) for p,t in jobs}
                    else:claims=issue_group(f,jobs,workers)
                    elapsed=time.monotonic()-start
                    require([claims[rt(p)] for p,t in jobs]==part,'graph, node or digest changed')
                    row=dict(half=i,workers=workers,seconds=elapsed,nodes=sum(x['nodes'] for x in part),
                             paths=[p.hex() for p,t in jobs],digests=[x['digest'] for x in part])
                    report.append(row)
                    print('PAIRED',i,workers,len(jobs),row['nodes'],elapsed,flush=True)
        finally:u.close()
    atomic(HOME56/'paired.json',dict(profile=ident8(),base=HASH55,label=label,rows=report))
    print('END PAIRED',sum(x['seconds'] for x in report if x['workers']==1)/sum(x['seconds'] for x in report if x['workers']==8),flush=True)
if __name__=='__main__':paired()
