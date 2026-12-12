"""Data-only acceleration for the sealed v50 state, also export explicit pending AND edges."""
from engine51 import *
from pilot50 import Safe
import io,pickle
from cascade49 import Forest
def obligations(f):
    rows=[]
    for k,p in f.paths.items():
        if k not in f.gaps:continue
        b=f.actions[k];a=p+bytes([b]);ws=f.rank[rt(a)][:8]
        require([w for w in ws if rt(a+bytes([w])) not in f.trees]==f.gaps[k],'bad edge')
        rows.append(dict(path=p.hex(),b=b,order=ws,need=f.gaps[k]))
    return sorted(rows,key=lambda x:x['path'])
def fast51():
    initdb();cache=HOME51/'forest.dat';seal=HOME51/'forest.json'
    if not seal.exists():
        f=restore()
        raw=pickle.dumps({k:getattr(f,k) for k in ('paths','actions','source','ordered','rank','trees')},5)
        with cache.with_suffix('.tmp').open('xb') as stream:stream.write(raw)
        cache.with_suffix('.tmp').replace(cache)
        atomic(HOME51/'before.json',dict(base=SNAP,profile=ident8(),open=obligations(f)))
        atomic(seal,dict(base=SNAP,profile=ident8(),digest=sha(raw).hex(),open=sha((HOME51/'before.json').read_bytes()).hex()))
    else:
        raw=cache.read_bytes();m=read(seal)
        require(m['base']==SNAP and m['profile']==ident8() and sha(raw).hex()==m['digest'] and sha((HOME51/'before.json').read_bytes()).hex()==m['open'],'corrupt state')
        f=Forest.__new__(Forest);f.__dict__.update(Safe(io.BytesIO(raw)).load())
        setup(f);f.propagate()
    require(report8(f)['rows']==read(R3/'pressure.json')['rows'] and obligations(f)==read(HOME51/'before.json')['open'],'open graph')
    return f
def boundary(f):
    tasks={};duplicates=0
    for k,miss in f.gaps.items():
        a=f.paths[k]+bytes([f.actions[k]])
        for w in f.rank[rt(a)]:
            if w in miss:continue
            q=a+bytes([w]);j=rt(q)
            if j in f.ready:continue
            if j in tasks:duplicates+=1;continue
            tasks[j]=(q,f.trees[j])
    return tasks
if __name__=='__main__':
    f=fast51();extra=boundary(f)
    counts=Counter(t[0] for p,t in extra.values());sizes=[len(V.plan_json(q,t)['nodes']) for q,t in extra.values()]
    print('BOUNDARY',counts,len(sizes),sum(sizes),max(sizes),flush=True)
