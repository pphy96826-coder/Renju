"""A replay-cost limited selective generator. Raw output is untrusted."""
from functools import lru_cache
from seven import HERE, json, token, verify, need
from checklocks import guard, must
import ctypes as C

@lru_cache(None)
def engine():
    f=C.CDLL(str(HERE/'quiet78/quiet78.so')).quiet78
    f.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_uint64]+[C.c_int]*7
    f.restype=C.c_char_p
    return f

def raw(q,d=19,cap=500000,lock=-1,width=8,skip=0,replay=400000,mode=0,prep=1,quiet=6):
    need(type(q)is bytes and type(cap)is int and 0<cap<2**63,'invalid input')
    need(all(type(n)is int and -1<=n<2**31 for n in (d,lock,width,skip,replay,mode,prep,quiet)),'invalid option')
    pinned=must(q)
    if pinned>=0:
        need(lock in (-1,pinned),'wrong locked move')
        lock=pinned
    x=engine()(q,len(q),d,cap,lock,width,skip,replay,mode,prep,quiet)
    if not x:raise ValueError('invalid input or search options')
    stats=json.loads(x)
    return stats.pop('nodes',None),stats

def search(q,d=19,cap=500000,lock=-1,width=8,skip=0,replay=400000,mode=0,prep=1,quiet=6):
    t,s=raw(q,d,cap,lock,width,skip,replay,mode,prep,quiet)
    if t:
        if not guard(q,t):return None,dict(s,lock_conflict=True)
        r=verify(q,token(q,t),d,max(lock,must(q)))
        need(r['nodes']<=s['estimate']<=replay,'replay cost mismatch')
        s['replay']=r
    return t,s
