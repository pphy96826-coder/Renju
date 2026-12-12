"""Independent verification batches with an exclusive commit step."""
from drive74 import *
import issue74
def collected(f,items):
    from project74 import batchsign
    try:ready=batchsign(items,n=9)
    except Exception as error:
        print("SERIAL_RECHECK",type(error).__name__,str(error)[:180],flush=True)
        ready=[]
        with mp.get_context('fork').Pool(min(len(items),6)) as pool:
            for proof,toks in pool.imap_unordered(signed,items):ready.append((proof,toks))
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
