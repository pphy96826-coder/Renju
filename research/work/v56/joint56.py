"""Reconstruct all successful subproofs, then solve shared child sets, with bounded retries."""
from near56 import *
def jobs(w,todo,near,cap):
    # Work on the shortest unresolved continuations. Hard replies get bounded retries.
    usage=Counter(rt(q) for ps in todo.values() for q in ps)
    def priority(p):
        i,depth,prefix,single,gain,group=w.rank[rt(p)]
        cost=sum((1+1.9*w.tried[rt(t)])/usage[rt(t)] for t in todo[p])
        return (cost/(1+single*1.3+.7*gain/group+.3*(i>=4)+2.5*(rt(p) in near)),group,-depth,i,p)
    queue={};heads=[]
    for p in sorted(todo,key=priority):
        qs=todo[p]
        hard=rt(p) in near
        if any(len(q)>=34 or w.tried[rt(q)]>=(3 if hard else 2) for q in qs):continue
        if len(queue)+len(qs)>cap:continue
        for q in qs:queue.setdefault(rt(q),q)
        heads.append(p)
        if len(queue)==cap:break
    print('ORDER',len(heads),len(queue),sum(rt(p) in near for p in heads),dict(Counter(len(q) for q in queue.values())),flush=True)
    return list(queue.values())
def main():
    for _ in range(160):
        guard56()
        if 'END NEAR' in (HOME56/'near56.log').read_text():break
        time.sleep(2)
    else:raise RuntimeError('pilot did not finish')
    f=restore56();ps,orig=goal(f);near=set(map(rt,ps));grow(f)
    seed=read(HOME56/'near.json')
    require(seed['base']==HASH55 and seed['origins']==orig and seed['profile']==ident8(),'pilot')
    with tempfile.TemporaryDirectory(dir=HOME56) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Plan(f,u);previous(f,w);w.tried.clear()
            w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S55/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
            labels=seed['labels'][:]
            for label in labels:w.ingest(str(HOME56/label))
            expected={rt(bytes.fromhex(h)) for h in read(HOME56/labels[-1]/'plan.json')['tasks']}
            budgets=[(5,99),(6,98),(7,87),(8,84),(9,76)]
            for j in range(len(budgets)+1):
                guard56();todo=w.examine()
                require(expected<=set(w.claims),'lost a proof')
                print('JOINT',j,len(w.claims),'near',len(set(w.claims)&near),'branches',sum(0==sum(s in orig[h] for h in orig if rt(bytes.fromhex(h)) not in w.claims) for s in set(sum(orig.values(),[]))),flush=True)
                mark='rush-issued'+str(j);repair51.receipt(w.claims,mark)
                record=dict(base=HASH55,profile=ident8(),inputs=list(labels),labels=[mark],todo={p.hex():[q.hex() for q in ts] for p,ts in todo.items()})
                atomic(HOME56/'rush.json',record)
                if not todo or j==len(budgets):break
                sec,cap=budgets[j];tasks=jobs(w,todo,near,cap)
                if not tasks:break
                tag='rush-work'+str(j);root=HOME56/tag
                if not (root/'summary.json').exists():
                    solve50.Adaptive=Sprint
                    work(f,str(root),tasks,{},sec,450,12)
                require(read(root/'plan.json')['tasks']==[p.hex() for p in tasks],'drift')
                w.ingest(str(root));labels.append(tag)
            guard56();require(not (HOME56/'joint.json').exists(),'would overwrite')
            repair51.receipt(w.claims,'joint-issued')
            record['labels']=['joint-issued'];atomic(HOME56/'joint.json',record)
            print('END JOINT',len(w.claims),flush=True)
        finally:u.close()
if __name__=='__main__':main()
