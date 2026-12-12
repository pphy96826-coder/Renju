"""Retain verified width-four fragments outside the capped live checkpoints."""
import os,time,json,gzip,hashlib
from pathlib import Path
from collections import ChainMap
from focus import required
def stage(V,s,q,graph,needed):
    if not q.startswith(s.p) or not V.valid(q) or len(q)%2:raise ValueError('root')
    if V.board(bytes(graph['path']))!=V.board(q):raise ValueError('wrong board')
    g=dict(graph,path=list(q))
    patch={}
    for k,order in required(V,g).items():
        old=s.frozen.get(k,[])
        if old[:len(order)]==order:continue
        if old!=order[:len(old)] or needed.get(k)!=order:raise ValueError('frozen prefix conflict')
        patch[k]=order
    n=V.verify_phase(s.r,g,q,4,ChainMap(patch,s.frozen),s.h,max_ply=35)
    if n!=len(g['nodes']):raise ValueError('orphan nodes')
    return V.from_json(g),patch
def replay(V,s,p,pool):
    k=V.board(p).hex()
    g,needed=pool[k]
    t,patch=stage(V,s,p,g,needed)
    s.frozen.update(patch)
    return t
def save(V,s):
    out=V.W/'advance-v41';accepted={};size=0;deadline=time.monotonic()+12
    for k,(p,t) in sorted(s.exports.items(),key=lambda z:len(z[1][0])):
        if not V.scoped_room() or size>8000 or time.monotonic()>deadline:break
        if k in s.pool or k in s.seeds:continue
        g=V.plan_json(p,t)
        if len(g['nodes'])>1000:continue
        V.verify_phase(s.r,g,p,4,s.frozen,s.h,max_ply=35)
        accepted[k]=g;size+=len(g['nodes'])
    raw=gzip.compress(json.dumps(dict(width=4,cap=35,root=s.tag,graphs=accepted),separators=(',',':')).encode(),compresslevel=4)
    if len(raw)<4*1024*1024 and sum(f.stat().st_size for f in out.glob('saved-*.gz'))+len(raw)<24*1024*1024:
        name=out/('saved-'+s.tag+'-'+hashlib.sha256(raw).hexdigest()+'.json.gz')
        tmp=name.with_suffix('.incoming');tmp.write_bytes(raw);tmp.replace(name)
        V.report(dict(event='v41-ledger-saved',root=s.tag,entries=len(accepted),bytes=len(raw)))
