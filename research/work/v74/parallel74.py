"""Independent verification batches with an exclusive commit step."""
from drive74 import *
import issue74
def collected(f,items):
    ready=[]
    with mp.get_context('fork').Pool(min(len(items),7)) as pool:
        for proof,toks in pool.imap_unordered(signed,items):
            ready.append((proof,toks))
    with (D74/'commit.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        for c,toks in ready:
            h=bytes(c['graph']['path']).hex()
            record(c)
            atomic(D74/'markers'/(h+'.json'),toks)
            print('CLOSED',h,c['digest'],c['nodes'],len(toks),flush=True)
        ranks74()
def dispatch(f,items):
    if not items:return
    while len(issue74.streams)>=4:
        issue74.streams[0][0].join();issue74.pending()
    keys=[rt(p) for p,t in items]
    require(len(set(keys))==len(keys),'duplicate publication')
    proc=mp.get_context('fork').Process(target=collected,args=(f,items))
    proc.start();issue74.streams.append((proc,keys))
    print('VERIFYING',proc.pid,len(items),'active',len(issue74.streams),flush=True)
