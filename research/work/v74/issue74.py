"""Asynchronous publication. Only validated, fully replayed receipts are visible to releases."""
from drive74 import *
import traceback
streams=[]
def pending(block=False):
    ready=set()
    for proc,keys in streams[:]:
        proc.join(None if block else 0)
        if proc.exitcode is None:
            ready.update(keys)
        else:
            streams.remove((proc,keys))
            if proc.exitcode:
                print('VERIFY_FAILED',proc.exitcode,flush=True)
                ranks74()
    return ready
def send(f,items):
    if not items:return
    if streams:pending(True)
    keys=[rt(p) for p,t in items]
    require(len(set(keys))==len(keys),'duplicate verification')
    proc=mp.get_context('fork').Process(target=publish74,args=(f,items))
    proc.start();streams.append((proc,keys))
    print('VERIFYING',proc.pid,len(items),flush=True)
