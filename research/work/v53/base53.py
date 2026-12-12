"""Rebuild the v52 forest in a separate rank store and validate it before every experiment."""
from pathlib import Path
import sys
HOME53=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME53.parent/'solver-v52'/'src'))
from reload52 import *
from ladder52 import Rich,grow,chosen,stage,schedule,NORTH
import base52,ladder52
S52=HOME52/'result'
HASH52='37d12c6a3a6e564abfde412725dc68065a02a6fb2234bb77b16f4c383b8eabfa'
DB53=HOME53/'order.sqlite'
def live53():return active() and not (HOME53/'STOP').exists()
def guard53():
    guard52()
    require(live53() and read(HOME52/'current.json')['sha256']==HASH52 and sha((S52/'delta.json').read_bytes()).hex()==HASH52,'wrong basis')
    require(sha((S52/'frontier.json').read_bytes()).hex()=='d48617989223ea26bf4e255b46f496ed5260910856b10c6c11c229e3570a2f84','wrong frontier')
def restore53():
    guard53()
    with (HOME53/'init.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not DB53.exists():
            tmp=DB53.with_suffix('.new')
            with sqlite3.connect((HOME52/'order.sqlite').as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(tmp) as dst:src.backup(dst)
            src.close();dst.close();tmp.replace(DB53)
        base52.DB52=base51.DB=DB53
        initdb();cache=HOME53/'forest.dat';seal=HOME53/'forest.json'
        if not seal.exists():
            f=resume52()
            raw=pickle.dumps({k:getattr(f,k) for k in ('paths','actions','source','ordered','rank','trees')},5)
            cache.with_suffix('.tmp').write_bytes(raw);cache.with_suffix('.tmp').replace(cache)
            atomic(seal,dict(base=HASH52,profile=ident8(),digest=sha(raw).hex()))
        else:
            raw=cache.read_bytes();h=read(seal)
            require(h['base']==HASH52 and h['profile']==ident8() and sha(raw).hex()==h['digest'],'cache')
            f=Forest.__new__(Forest);f.__dict__.update(Safe(io.BytesIO(raw)).load())
            setup(f);f.propagate();cover_actual(f)
    solve50.safe=live53;seal51.live=live53
    require(repair8.STORE==DB53 and report8(f)['rows']==read(S52/'pressure.json')['rows'] and len(f.maximal)==403,'base')
    require([p.hex() for p in f.frontier()]==read(S52/'frontier.json')['paths'] and obligations(f)==read(S52/'edges.json')['open'],'edges')
    print('RESUME53',len(f.ready),len(f.gaps),len(f.frontier()),flush=True)
    return f
def warm53(rich=True):
    prefer();f=restore53();grow(f)
    waves50.live=set();guide50.library=Rich(f.trees) if rich else Bank(f.trees)
    return f
def name53(name):return '../solver-v53/'+name
def batch(f,name,jobs,sec,ms,n=10):
    guard53();return runbatch(f,str(HOME53/name),jobs,sec,ms,n,True)
def recover52(groups):
    f=warm53();pairs=chosen(groups)
    d=read(HOME52/'south-stage9/index.json');labels=list(d['labels'])
    d['todo']={h:v for h,v in d['todo'].items() if h in {p.hex() for p,_ in pairs}}
    require(set(d['todo'])=={p.hex() for p,_ in pairs},'partial')
    load50(f,labels)
    slug='carry'
    for i in range(9):
        sec,ms,cap=[(13,2400,81),(15,2700,84),(14,2650,76),(16,3200,70),(18,3700,68),(19,4100,58),(20,4450,54),(22,4800,50),(24,5400,48)][i]
        jobs=schedule(d,labels,sec,ms,cap)
        if not jobs:break
        name=slug+'-work'+str(i)
        batch(f,name,jobs,sec,ms,11)
        labels.append(name53(name))
        d=stage(f,pairs,labels,name53(slug+'-stage'+str(i)))
        atomic(HOME53/(slug+'.json'),dict(base=HASH52,profile=ident8(),stage=slug+'-stage'+str(i),labels=labels))
        if not d['todo']:break
    print('END CARRY',i,d['left'],flush=True)
if __name__=='__main__':recover52([('E11','F11'),('F10','E9'),('E11','D10')])

