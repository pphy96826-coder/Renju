"""Resume a sealed width-8 snapshot with a private frozen-reply extension database."""
from pathlib import Path
import sys
HOME52=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME52.parent/'solver-v51'/'src'))
from offset51 import *
import base51,engine51,seal51,seed50,solve50
M=HOME51/'mapped'
BASE='f6b85ffd2ce02b847f28fafd863e008882d1fa83deafc4f692b16b81373eed0a'
DB52=HOME52/'order.sqlite'
def active():
    return live() and not (HOME52/'STOP').exists()
def guard52():
    guard()
    require(active() and sha((M/'delta.json').read_bytes()).hex()==BASE and sha((M/'frontier.json').read_bytes()).hex()=='be179bc3ac049a8ccca9a28b71431812ee0b5f050f7cac9cf09dc70015a23bd9','predecessor moved')
def restore52():
    guard52()
    with (HOME52/'init.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not DB52.exists():
            tmp=DB52.with_suffix('.new')
            with sqlite3.connect((HOME51/'order.sqlite').as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(tmp) as dst:src.backup(dst)
            src.close();dst.close();tmp.replace(DB52)
        base51.DB=DB52
        initdb();cache=HOME52/'forest.dat';seal=HOME52/'forest.json'
        if not seal.exists():
            f=fast51()
            meta=read(M/'delta.json')
            apply(f,meta['labels'])
            for stage in meta['stage']:promote(f,stage)
            replace_internal(f,meta['offset'])
            raw=pickle.dumps({k:getattr(f,k) for k in ('paths','actions','source','ordered','rank','trees')},5)
            cache.with_suffix('.tmp').write_bytes(raw);cache.with_suffix('.tmp').replace(cache)
            atomic(seal,dict(base=BASE,profile=ident8(),digest=sha(raw).hex()))
        else:
            raw=cache.read_bytes();h=read(seal)
            require(h['base']==BASE and h['profile']==ident8() and sha(raw).hex()==h['digest'],'cache')
            f=Forest.__new__(Forest);f.__dict__.update(Safe(io.BytesIO(raw)).load())
            setup(f);f.propagate()
    solve50.safe=active;seal51.live=active
    cover_actual(f)
    require(report8(f)['rows']==read(M/'pressure.json')['rows'] and len(f.maximal)==555,'wrong base')
    require([p.hex() for p in f.frontier()]==read(M/'frontier.json')['paths'] and obligations(f)==read(M/'edges.json')['open'],'bad edges')
    print('RESUMED',len(f.ready),len(f.gaps),len(f.frontier()),flush=True)
    return f
def search52():
    prefer();f=restore52()
    waves50.live=set();guide50.library=Bank(f.trees)
    return f
def family(depth,slug):
    f=search52()
    groups=[d for d in impacts(f) if d['depth']==depth]
    groups.sort(key=lambda d:(-d['gain']/len(d['paths']),-d['links'],d['prefix'],d['paths']))
    labels=[];counts=Counter()
    for i in range(max(map(lambda d:len(d['paths']),groups))):
        guard52()
        jobs=[bytes.fromhex(g['paths'][i]) for g in groups if i<len(g['paths'])]
        jobs=[q for q in jobs if rt(q) not in f.trees]
        if not jobs:continue
        label=slug+'-'+str(i)
        c=runbatch(f,str(HOME52/label),jobs,sec=18 if not i else 15,ms=2400 if not i else 2100,n=14,follow=bool(labels))
        labels.append(label);counts.update(c)
        done=[p for g in groups for p in g['paths'] if rt(bytes.fromhex(p)) in f.trees]
        atomic(HOME52/(slug+'.json'),dict(base=BASE,profile=ident8(),labels=labels,counts=counts,closed=done))
        print('PROGRESS',len(done),counts['before_engine'],flush=True)
    print('DONE',slug,len(labels),flush=True)
if __name__=='__main__':family(10,'ten')

