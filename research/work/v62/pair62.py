"""Work in an isolated rank extension of the authenticated v61 search.
Search each real position belonging to the two E5 branches and every unsolved reply to Black G6."""
from pathlib import Path
import sys,io,pickle
HOME62=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME62.parent/'solver-v61'/'src'))
from reload61 import *
from patch60 import Focus,prune,defense
from transfer50 import move
import types
S61=HOME61/'result'
HASH61='0ad74beb6a3ad21f6632289266568986dc981997130ae8a7deaee09367ea1c09'
DB62=HOME62/'search.sqlite'
def live62():return live61() and not (HOME62/'STOP').exists()
def locked62():
    locked61()
    require(live62() and read(HOME61/'current.json')==read(HOME61/'sealed-result.json') and sha((S61/'delta.json').read_bytes()).hex()==HASH61==read(HOME61/'current.json')['sha256'],'v61 changed')
def bind62(f,db):
    repair8.STORE=seed50.stitch8.STORE=db;supplements(f)
    repair51.HOME51=HOME62;solve50.safe=live62;seal51.live=live62
def init():
    locked62();t=time.monotonic()
    if not (HOME62/'replay.json').exists():
        f=resume61()
        raw=pickle.dumps({k:getattr(f,k) for k in ('paths','actions','source','ordered','rank','trees')},5)
        (HOME62/'replay.dat').write_bytes(raw)
        atomic(HOME62/'replay.json',dict(base=HASH61,digest=sha(raw).hex(),profile=ident8()))
    else:
        prefer();raw=(HOME62/'replay.dat').read_bytes()
        require(read(HOME62/'replay.json')==dict(base=HASH61,digest=sha(raw).hex(),profile=ident8()),'old image')
        f=Forest.__new__(Forest);f.__dict__.update(Safe(io.BytesIO(raw)).load())
        repair8.forest=f;repair8.profile=bytes.fromhex(ident8())
    bind62(f,DB61);f.propagate()
    require(cover_actual(f)==read(S61/'coverage.json') and report8(f)['rows']==read(S61/'pressure.json')['rows'],'coverage')
    require(obligations(f)==read(S61/'edges.json')['open'] and [q.hex() for q in f.frontier()]==read(S61/'frontier.json')['paths'],'frontier')
    require(len(f.ready)==39806 and len(f.gaps)==67 and len(f.maximal)==136 and not f.bypassed,'base')
    print('RELOAD v61',len(f.frontier()),time.monotonic()-t,flush=True)
    return f
def stage(f):
    if not DB62.exists():copy_db(HOME61/'cross.sqlite',DB62)
    bind62(f,DB62)
    actions,attempts=warm(f)
    return actions,attempts
def parents():
    return sorted([bytes.fromhex(p) for p in read(HOME61/'exchange-61'/'plan.json')['tasks']])
def targets62():
    todo=[];ms=[]
    for p in parents():
        doc=read(HOME61/'direct-61'/'plan.json')
        require(p.hex() in doc['tasks'] and p[-1]==154,'E5')
        a=p+bytes([141])
        c=[]
        for tag in ['direct-61','exchange-61']:
            x=next(x for x in pack(str(HOME61/tag)) if x['path']==p.hex())
            c.append(next(z for z in x['gaps'] if z['a']==a.hex()))
        require(c[0]['miss']==c[1]['miss'] and c[0]['ws']==c[1]['ws'],'different search')
        ms.append(c[0]['miss'])
        todo.extend([a+bytes([w]) for w in c[0]['miss']])
    require(len(todo)==9 and len(set(ms[0])&set(ms[1]))==4,'group')
    return todo
def start():
    f=init();stage(f)
    tasks=targets62()
    require(all(q[-1] in f.rank[rt(q[:-1])][:8] for q in tasks),'order changed')
    print('PAIR',[seq(q[-5:]) for q in tasks],flush=True)
    path=HOME62/'pair-0'
    if not (path/'summary.json').exists():
        solve50.Adaptive=Focus;work(f,str(path),tasks,{},16,450,9)
    require(read(path/'plan.json')['tasks']==[q.hex() for q in tasks],'different tasks')
    print('END PAIR',flush=True)
if __name__=='__main__':start()
