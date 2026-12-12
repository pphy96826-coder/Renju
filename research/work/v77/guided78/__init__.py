"""Low-overhead Black ranking hints for v77. Only scheduling, never a proof or cutoff."""
from functools import lru_cache
from pathlib import Path
import gzip,json
from orient import canon,T,INV,gate,colored,PINS,group,TAG

@lru_cache(None)
def _load():
    exact={};sym={}
    data={}
    for name in ('hints.json.gz','plus.json.gz'):
        path=Path(__file__).with_name(name)
        if path.exists():data.update(json.loads(gzip.decompress(path.read_bytes())))
    for h,bs in data.items():
        q=bytes.fromhex(h)
        exact[colored(q)]=bs
        k,i=canon(q)
        # Do not project a forced *policy* choice onto an unlocked board.
        if colored(q)not in PINS:sym.setdefault(k,bytes(bs).translate(T[i]))
    return exact,sym

def lookup(q):
    """Return [] when this archive has no matching colored board."""
    if len(q)<4 or len(q)%2 or group(q)not in TAG:return []
    k=colored(q)
    if k in PINS:return [PINS[k]]
    exact,sym=_load()
    if k in exact:return list(exact[k])
    k,j=canon(q)
    return list(sym.get(k,b'').translate(T[INV[j]]))

def suggest(q,count=10):
    """As gate(q,count), with the learned recommendations first."""
    if count<=0:return []
    bs=lookup(q)
    if len(bs)<count:bs=list(dict.fromkeys([*bs,*gate(q,count)]))
    return bs[:count]

def diversify(q,count=10):
    """Prefer up to three fresh moves, keep most top gate moves at fixed width."""
    if count<=0:return []
    base=gate(q,count)[:count];h=lookup(q)
    if not h:return base
    new=[b for b in h if b not in base]
    return list(dict.fromkeys([*h[:2],*new[:min(3,count//3)],*base,*h]))[:count]

def reorder(q,moves):
    """Stable ordering of a caller-supplied candidate list. Never add/remove a move."""
    rt={b:i for i,b in enumerate(lookup(q))}
    return sorted(moves,key=lambda b:rt.get(b,len(rt)))
