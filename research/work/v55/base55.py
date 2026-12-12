"""Build a private, hash-checked cache of the fully replayed v54 snapshot."""
from pathlib import Path
import sys
HOME55=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME55.parent/'solver-v54'/'src'))
from reload54 import *
import base54
from pilot50 import score,pick,step
HASH54='1d9fe35aece665f5dd0079ef6b95bde209f0c1ab6b1efa82e5d43d84f23d3f20'
S54=HOME54/'integrated'
DB55=HOME55/'order.sqlite'
def live55():return live54() and not (HOME55/'STOP').exists()
def guard55():
    guard54()
    require(live55() and read(HOME54/'current.json')['sha256']==HASH54 and sha((S54/'delta.json').read_bytes()).hex()==HASH54,'v54 lineage')
    require(sha((S54/'frontier.json').read_bytes()).hex()=='edd61af45eb81babbeb62e9f98ab1bf9112246ac1b5e88946949e11da179f6e5','frontier')
def restore55():
    guard55();prefer()
    with (HOME55/'init.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not DB55.exists():
            tmp=DB55.with_suffix('.new')
            with sqlite3.connect(DB54.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(tmp) as dst:src.backup(dst)
            src.close();dst.close();tmp.replace(DB55)
        base54.DB54=base53.DB53=base52.DB52=base51.DB=DB55
        initdb()
        cache=HOME55/'forest.dat';seal=HOME55/'forest.json'
        if not seal.exists():
            f=resume54()
            raw=pickle.dumps({k:getattr(f,k) for k in ('paths','actions','source','ordered','rank','trees')},5)
            cache.with_suffix('.tmp').write_bytes(raw);cache.with_suffix('.tmp').replace(cache)
            atomic(seal,dict(base=HASH54,profile=ident8(),digest=sha(raw).hex()))
        else:
            raw=cache.read_bytes();h=read(seal)
            require(h['base']==HASH54 and h['profile']==ident8() and sha(raw).hex()==h['digest'],'cache')
            f=Forest.__new__(Forest);f.__dict__.update(Safe(io.BytesIO(raw)).load())
            setup(f);f.propagate();cover_actual(f)
    solve50.safe=live55;seal51.live=live55;repair51.HOME51=HOME55
    require(repair8.STORE==DB55 and report8(f)['rows']==read(S54/'pressure.json')['rows'] and len(f.maximal)==353,'wrong snapshot')
    require([p.hex() for p in f.frontier()]==read(S54/'frontier.json')['paths'] and obligations(f)==read(S54/'edges.json')['open'],'edges')
    print('READY55',len(f.ready),len(f.gaps),len(f.frontier()),flush=True)
    return f
def name55(name):return '../solver-v55/'+name
def active55(f):
    grow(f);waves50.live=set()
    guide50.library=Rich(f.trees)
def ranks55():
    return {rt(bytes.fromhex(h)):(i,g['depth'],g['prefix'],s,g['gain'],len(g['paths'])) for g in read(S54/'next.json')['groups'] for h,i,s in zip(g['paths'],g['indices'],g['single'])}
if __name__=='__main__':
    f=restore55()
    print('OK',len(ranks55()),flush=True)
