"""Persistent search workers. Incremental cache entries refer only to proofs held by the parent.
Workers produce untrusted search records. The parent independently reconstructs all dependencies.
"""
from drive74 import *
import rapid74,hunt74,atexit,traceback
from collections import ChainMap,deque
from itertools import islice
from multiprocessing.connection import wait
pool={};base=0;used=0
def receive(pipe):
    f=repair8.forest
    f.trees=ChainMap({},f.trees)
    f.rank=ChainMap({},f.rank)
    rapid74.initworker()
    while True:
        msg=pipe.recv()
        if msg is None:break
        op,payload=msg
        try:
            if op=='delta':
                folder,file=payload;rapid74.outdir=folder
                trees,denied,ntimes,hints=pickle.loads(file.read_bytes())
                f.trees.maps[0].update(trees)
                hunt74.avoid=denied;hunt74.attempts=ntimes;hunt74.hints=hints
                pipe.send(('ready',os.getpid()))
            elif op=='job':
                pipe.send(('ok',rapid74.perjob(payload)))
            else:raise ValueError('bad worker protocol')
        except Exception:
            pipe.send(('error',traceback.format_exc()))
            break
def close():
    global pool,base,used
    for c,p in pool.items():
        with suppress(Exception):c.send(None)
    for c,p in pool.items():
        p.join(3);c.close()
        if p.is_alive():p.terminate();p.join(2)
    pool={};base=0;used=0
atexit.register(close)
def start(n):
    global base
    for i in range(n):
        rx,sx=mp.get_context('fork').Pipe()
        p=mp.get_context('fork').Process(target=receive,args=(sx,),daemon=True)
        p.start();sx.close();pool[rx]=p
    base=len(repair8.forest.trees)
    print('RESIDENT',n,base,flush=True)
def news():
    global base
    trees=repair8.forest.trees
    recent={}
    for k,z in islice(trees.items(),base,None):
        if z[0]=='g':recent[k]=('g',z[1],(),{})
        else:recent[k]=z
    base=len(trees)
    return recent
def batch(folder,jobs,n):
    global used
    import issue74
    folder.mkdir(exist_ok=True)
    spec=[[p.hex(),t] for p,t in jobs]
    if (folder/'jobs.json').exists():require(spec==read(folder/'jobs.json'),'altered replay')
    else:atomic(folder/'jobs.json',spec)
    require(len(set(rt(q) for q,s in jobs))==len(jobs)>0,'duplicate')
    fast=folder/'planner.txt'
    fast.write_text((D74/'src/priority74.py').read_text())
    if (D74/'refresh').exists():
        (D74/'refresh').unlink();close()
        import importlib
        importlib.reload(hunt74)
        rapid74.Rapid=hunt74.Hunter
    if not pool:start(46)
    t=time.monotonic()
    recent=news();used+=1
    data=D74/'worker-updates.tmp'
    data.write_bytes(pickle.dumps((recent,hunt74.avoid,hunt74.attempts,getattr(hunt74,'hints',{})),protocol=5))
    print('LAUNCH',folder.name,len(pool),len(jobs),'service',used,'cache_new',len(recent),flush=True)
    backlog=deque(jobs);active=set(pool)
    try:
        for pipe in active:pipe.send(('delta',(folder,data)))
        while active:
            changed=wait(active,timeout=75)
            if not changed:raise TimeoutError('workers timed out')
            for pipe in changed:
                status,z=pipe.recv()
                if status=='error':raise RuntimeError(z)
                if status=='ok' and z[1]:print('T',z[0],*z[1],flush=True)
                if backlog:pipe.send(('job',backlog.popleft()))
                else:active.remove(pipe)
        data.unlink(missing_ok=True)
    except Exception:
        print('RESIDENT_RETRY',traceback.format_exc(),flush=True)
        close();return rapid74.rapidbatch(folder,jobs,36)
    counts=Counter()
    for doc in rapid74.packrapid(folder):
        counts.update(doc['counts']);counts['done']+=doc['closed'];counts['records']+=len(doc['records'])
    atomic(folder/'complete.json',dict(seconds=time.monotonic()-t,counts=counts,resident=used))
    print('END',folder.name,round(time.monotonic()-t,2),dict(counts),flush=True)
    issue74.pending()
