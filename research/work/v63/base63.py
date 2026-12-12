"""Reconstruct v62 once, then restore by hash plus complete comparison of parent links and outstanding targets."""
from pathlib import Path
import sys,io,pickle,types
HOME63=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME63.parent/'solver-v62'/'src'))
from reload62 import *
from engine62 import offer,pack_todo,refresh,summaries
from collections import defaultdict,Counter
import engine62,horizon62 as horizon
S62=HOME62/'result';HASH62='49b55fd195f86a3d0f8df9b376d544ece98781918c8a9099f161a5e01a615942'
SEARCH=HOME63/'search.sqlite'
def live63():return live62() and not (HOME63/'STOP').exists()
def locked63():
    locked62()
    require(live63() and read(HOME62/'current.json')==read(HOME62/'sealed-result.json') and sha((S62/'delta.json').read_bytes()).hex()==HASH62==read(HOME62/'current.json')['sha256'],'v62 changed')
def snapshot(name,d):
    raw=pickle.dumps(d,5)
    (HOME63/(name+'.dat')).write_bytes(raw)
    atomic(HOME63/(name+'.json'),dict(base=HASH62,profile=ident8(),digest=sha(raw).hex()))
def restore(name):
    raw=(HOME63/(name+'.dat')).read_bytes()
    require(read(HOME63/(name+'.json'))==dict(base=HASH62,profile=ident8(),digest=sha(raw).hex()),'cache digest')
    return Safe(io.BytesIO(raw)).load()
def use(f,path):
    repair8.STORE=seed50.stitch8.STORE=path
    repair51.HOME51=HOME63;solve50.safe=live63;seal51.live=live63
def init63():
    t=time.monotonic();locked63()
    if not (HOME63/'cache.json').exists():
        f=resume62()
        snapshot('cache',{k:getattr(f,k) for k in ('paths','actions','source','ordered','rank','trees')})
    else:
        prefer();f=Forest.__new__(Forest);f.__dict__.update(restore('cache'))
        repair8.forest=f;repair8.profile=bytes.fromhex(ident8())
    use(f,DBOUT);f.propagate()
    require(cover_actual(f)==read(S62/'coverage.json') and report8(f)['rows']==read(S62/'pressure.json')['rows'],'coverage')
    require(obligations(f)==read(S62/'edges.json')['open'] and [q.hex() for q in f.frontier()]==read(S62/'frontier.json')['paths'],'frontier')
    require(len(f.ready)==39807 and len(f.gaps)==66 and len(f.maximal)==137 and not f.bypassed,'base')
    print('LOADED v62',len(f.frontier()),round(time.monotonic()-t,3),flush=True)
    return f
def overlay63():
    if SEARCH.exists():return
    temp=HOME63/'scratch.sqlite';copy_db(HOME62/'turn29.sqlite',temp)
    stats={}
    with sqlite3.connect(temp) as db:
        for name in ['fair','twins']:
            path=HOME62/(name+'.sqlite')
            db.execute('attach database ? as prior',(path.as_uri()+'?mode=ro',))
            require(db.execute('select * from prior.profile').fetchall()==[(ident8(),)],'wrong scope')
            conflict=db.execute('select count(*) from prior.extra p join main.extra e using(h,a) where p.ord<>e.ord').fetchone()[0]
            added=db.execute('insert or ignore into main.extra select * from prior.extra').rowcount
            db.commit();db.execute('detach database prior');stats[name]=[added,conflict]
    db.close();temp.replace(SEARCH)
    atomic(HOME63/'extensions.json',stats)
    print('DB',stats,flush=True)
def planning63(f,u,actions,last):
    w=ParallelPlan.__new__(ParallelPlan);w.f=f;w.u=u;w.positions=f.frontier();w.actions=actions
    w.claims={};w.tried=Counter();w.origins={};w.costs={};w.invalid=set();w.errors=Counter()
    w.rank={rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S62/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
    w.solve=types.MethodType(prune,w);w.filtered=set();w.cache={};w.previous=Counter(last)
    return w
def build():
    f=init63();overlay63();use(f,SEARCH);supplements(f);t=time.monotonic()
    before=set(f.trees);actions,last=warm(f)
    with tempfile.TemporaryDirectory(dir=HOME63) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=planning63(f,u,actions,last)
            original=engine62.supplements
            # Read additions once per phase, even if several candidate ranks were missing.
            try:
                engine62.supplements=lambda f:None
                stats=engine62.seed(w)
            finally:engine62.supplements=original
            supplements(f)
            labels=read(HOME62/'joint.json')['inputs']+['fair-0','fair-1','fair-2','meet-0','replan-0','move29']
            for n in labels:
                for row in pack(str(HOME62/n)):
                    w.previous[rt(bytes.fromhex(row['path']))]+=1
                    for d in row['gaps']:
                        offer(w,bytes.fromhex(d['a']),d['ws'],d['miss'],d['value'])
                    for c in row['proofs']:
                        g=c['graph'];q=bytes(g['path']);reg=required(V,g)
                        require(validate8(g,reg,repair8.profile,35).hex()==c['digest'],'broken witness')
                        if not all(f.rank.get((q[:2].hex(),bytes.fromhex(k)),[])[:8]==ws for k,ws in reg.items()):stats['rank_skip']+=1;continue
                        def add(q,t):
                            k=rt(q)
                            if k in f.trees:return
                            f.trees[k]=t;stats['insert62']+=1
                            if t[0]=='g':
                                for v,sub in t[3].items():add(q+bytes([t[1],v]),sub)
                        add(q,V.from_json(g))
            extra={k:v for k,v in f.trees.items() if k not in before}
            snapshot('prior',(dict(actions),extra,dict(w.previous)))
            atomic(HOME63/'adopted.json',dict(base=HASH62,stats=stats,actions=len(actions),witnesses=len(extra)))
            print('INDEXED',len(actions),len(extra),stats,round(time.monotonic()-t,3),flush=True)
        finally:u.close()
if __name__=='__main__':build()
