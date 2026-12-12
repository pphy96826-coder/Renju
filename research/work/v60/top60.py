"""Attack the missing siblings of the nearest successful grafts without discarding their proven siblings."""
from climb60 import *
def candidates(f):
    base,_,_=loadsource(f)
    chosen={}
    gt.marks={(rt(q),t[0]) for q,(t,h) in base.items()};gt.allhash={h for t,h in base.values()}
    for wave in read(HOME60/'climbed.json')['waves']:
        for x in readwave(HOME60/wave['name']):
            c=x['proof'];g=c['graph'];q=bytes(g['path']);p=bytes.fromhex(x['origin'])
            if len(q)>len(p)+4:continue
            t=V.from_json(g);r=required(V,g)
            require(c['digest']==validate8(g,r,repair8.profile,35).hex() and all(f.rank[(q[:2].hex(),bytes.fromhex(h))][:8]==v for h,v in r.items()),'graft')
            used=set();descend(q,t,used)
            if not used:continue
            if p not in chosen or (len(q),-len(used),q)<chosen[p][0]:chosen[p]=((len(q),-len(used),q),q,t,used)
    require(len(chosen)==4,'targets')
    return chosen
def chain(f,u,chosen,export=False):
    missing={};closed={};rows={}
    for p,(_,q,tree,keep) in chosen.items():
        active=tree;plan=[]
        u.memo[rt(q)]=tree
        for i in range(len(q)-2,len(p)-1,-2):
            x=q[:i];a=q[:i+1];b=q[i];w=q[i+1]
            d=step(u,x,b)
            require(d and not d.get('terminal') and w in d['ws'],'broken branch')
            todo=[]
            for z in d['miss']:
                if z!=w:
                    child=a+bytes([z]);missing[rt(child)]=child;todo.append(child.hex())
            plan.append(dict(a=a.hex(),linked=w,others=todo))
            if not active or todo:active=None;continue
            kids={v:u.lookup(a+bytes([v])) for v in d['ws']};kids[w]=active
            active=('g',b,tuple(d['ws']),kids)
            u.memo[rt(x)]=active
            if export:
                graph=u.issue(x,active);found=set();descend(x,V.from_json(graph['graph']),found)
                closed[x.hex()]=dict(proof=graph,retained=sorted(found),origin=p.hex())
        rows[p.hex()]=plan
    return list(missing.values()),rows,closed
def run():
    locked60();f=restore60();actions,attempts=warm(f)
    path=HOME60/'finish.sqlite'
    if not path.exists():copy_db(HOME60/'graft.sqlite',path)
    repair8.STORE=seed50.stitch8.STORE=path;supplements(f)
    chosen=candidates(f)
    for p,(_,q,t,s) in chosen.items():print('BASE',seq(p),seq(q[len(p):]),len(s),flush=True)
    with tempfile.TemporaryDirectory(dir=HOME60) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=ParallelPlan.__new__(ParallelPlan);w.f=f;w.u=u;w.actions=actions;w.tried=Counter();w.errors=Counter();w.invalid=set()
            import types
            w.solve=types.MethodType(prune,w);w.filtered=set();w.cache={}
            todo,start,_=chain(f,u,chosen);atomic(HOME60/'initial-top.json',start)
            for i in range(4):
                w.cache={};w.filtered.clear();tasks={}
                for p in todo:
                    if i==0:tasks[rt(p)]=p;continue
                    ts=w.solve(p)
                    if len(ts)>18:continue
                    for q in ts:
                        if w.tried[rt(q)]>=2 or defense.exclude(q):continue
                        tasks[rt(q)]=q
                todo,rows,claims=chain(f,u,chosen,True)
                print('LEVEL',i,len(todo),len(tasks),len(claims),[seq(bytes.fromhex(h)) for h in claims],flush=True)
                atomic(HOME60/('top-'+str(i)+'.json'),dict(base=HASH59,remaining=rows,closed=claims))
                if not tasks or i==3:break
                name='sibling-'+str(i);dest=HOME60/name
                target=list(tasks.values())[:96]
                if not (dest/'summary.json').exists():
                    solve50.Adaptive=Focus;work(f,str(dest),target,{},15 if not i else 7,450,10)
                require(read(dest/'plan.json')['tasks']==[p.hex() for p in target],'drift')
                w.ingest(str(dest))
            print('END SIBLINGS',flush=True)
        finally:u.close()
if __name__=='__main__':run()


