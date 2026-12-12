"""Bounded pure caches used only while expanding the coordinator's frontier."""
import contextlib,functools,sys,time,json,hashlib
from drive74 import D74,rt,tactic,counter63,atomic,read,require,mp
import drive74,repair8,deeper67
key=functools.lru_cache(480000)(rt)
inspect=functools.lru_cache(360000)(tactic.inspect)
geom=tactic.refutes
shape=counter63.routes
@functools.lru_cache(260000)
def cached_threat(p,b,ws):
    return geom(p,b,ws)
@functools.lru_cache(140000)
def cached_routes(p,b,ws):
    return tuple(shape(p,b,ws))
@contextlib.contextmanager
def local():
    saved=[]
    def bind(mod,name,func):
        saved.append((mod,name,getattr(mod,name)))
        setattr(mod,name,func)
    try:
        # No search result, visit cost, lookup, mutable rank or cutoff is cached.
        # Counter-checks still fetch all later ranks from this wave's live view.
        for mod in [sys.modules['priority74'],drive74,deeper67,repair8]:
            bind(mod,'rt',key)
        bind(tactic,'inspect',inspect)
        bind(tactic,'refutes',lambda p,b,ws:cached_threat(p,b,tuple(ws)))
        bind(counter63,'routes',lambda p,b,ws:cached_routes(p,b,tuple(ws)))
        yield
    finally:
        for mod,name,value in reversed(saved):setattr(mod,name,value)

def digest(result):
    closed,needs,plans,s,redirected=result
    # Ordered exact proposals and the positions whose exploration was deferred.
    payload=([(p.hex(),t[0],repr(t[1])) for p,t in closed],
             [(p.hex(),[q.hex() for q in ts.values()],v) for p,ts,v in needs],
             sorted((o,k.hex()) for o,k in s.stuck),
             sorted((o,k.hex()) for o,k in redirected))
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
def legacy(fn,path):
    t=time.monotonic()
    x=fn()
    atomic(path,dict(seconds=time.monotonic()-t,hash=digest(x)))
def evaluate(fn,i):
    ref=D74/('baseline%03d.json'%i);test=i<3 or (D74/'compare_cache').exists()
    if test:
        proc=mp.get_context('fork').Process(target=legacy,args=(fn,ref))
        proc.start()
    start=time.monotonic()
    with local():x=fn()
    dt=time.monotonic()-start
    print('EXPAND',i,round(dt,4),key.cache_info(),flush=True)
    if test:
        proc.join(120)
        require(proc.exitcode==0,'baseline comparison')
        prior=read(ref);actual=digest(x)
        atomic(D74/('compare%03d.json'%i),dict(wave=i,cached_s=dt,original_s=prior['seconds'],old=prior['hash'],new=actual))
        require(actual==prior['hash'],'frontier mismatch')
        print('CACHE_TEST',i,round(prior['seconds'],4),round(dt,4),actual,flush=True)
        (D74/'compare_cache').unlink(missing_ok=True)
    return x
