"""Proof-carrying single-stone transfers. Every mask is independently replayable."""
from reach import *
import ctypes as C
from functools import lru_cache
import importlib.util
spec=importlib.util.spec_from_file_location('theorem',HERE.parent/'math_proof/transfer.py')
theorem=importlib.util.module_from_spec(spec);spec.loader.exec_module(theorem)
@lru_cache(maxsize=1)
def library():
    lib=C.CDLL(str(HERE/'cover75.so'))
    s=C.c_char_p;n=C.c_int
    lib.subset.argtypes=[s,n,s,n,s,n,s];lib.subset.restype=n
    return lib
def probe(p,pool,points):
    need(0<len(p)<=33 and all(0<len(x)<=20 and max(x)<225 for x in pool),'moves')
    raw=b''.join(x.ljust(20,b'\xff')for x in pool)
    out=C.create_string_buffer(max(1,len(points)*len(pool)))
    need(library().subset(p,len(p),raw,len(pool),bytes(points),len(points),out),'unsafe prefix')
    return out.raw
def cover(p,pool):
    """Each tuple in bulk or direct identifies a donor, its bound and a reply bitset."""
    remaining=ALL^mask(p)
    bulk=[];direct=[]
    if not pool:return bulk,direct
    trial=probe(p,pool,[225]);B=mask(p[::2]);W=mask(p[1::2])
    for i in sorted(range(len(pool)),key=lambda j:trial[j] or 999):
        d=trial[i]
        if not d or not remaining:continue
        bad,protected=theorem.line(B,W,pool[i],d)
        group=remaining&~(bad|protected)
        if group:
            bulk.append([i,d,group])
            remaining^=group
    pts=list(bits(remaining))
    if pts:
        evidence=probe(p,pool,pts);by=Counter()
        for idx,w in enumerate(pts):
            v=evidence[idx*len(pool):(idx+1)*len(pool)]
            d=min((x for x in v if x),default=0)
            if d:by[v.index(d),d]|=1<<w
        direct=[[j,d,m] for (j,d),m in sorted(by.items())]
    return bulk,direct
def verify(p,pool,pairs):
    """No trust in grouping. Replay every covered edge on its actual board."""
    used=0
    need(type(pairs) in (list,tuple) and len(pairs)==2,'format')
    for groups in pairs:
        for i,d,m in groups:
            need(all(type(x)==int for x in (i,d,m)) and 0<=i<len(pool)
                 and 0<d<=34-len(p) and d%2 and 0<m<=ALL and not m&(used|mask(p)),'bad partition')
            pts=list(bits(m));z=probe(p,[pool[i]],pts)
            need(z==bytes([d])*len(pts),'unverified tactical line')
            used|=m
    return used
