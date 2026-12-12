"""Rebuild the proof frontier once, then plan with a fresh strategy between waves."""
from drive74 import *
import drive74,rapid74,importlib
initialplan=drive74.plan
initialrapid=rapid74.Rapid
def nextwave(f,qs,book,counter,alt,i):
    global generation
    started=time.monotonic()
    generation=(Path(__file__).parent/'strategy74.py').read_text()
    namespace=dict(original=initialplan,Worker=initialrapid)
    exec(compile(generation,'strategy74.py','exec'),namespace)
    drive74.Reach=namespace.get('Explorer',Reach)
    rapid74.Rapid=namespace.get('Hunter',initialrapid)
    jobs=namespace['schedule'](f,qs,book,counter,alt,i)
    print('PLAN_TIME',i,round(time.monotonic()-started,3),flush=True)
    return jobs
def launch(d,jobs,n):
    d.mkdir(exist_ok=True)
    fast=d/'planner.txt'
    if not fast.exists():fast.write_text(generation)
    rapidbatch(d,jobs,46)
if __name__=='__main__':
    lock=(D74/'schedule.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX)
    generation=''
    drive74.plan=nextwave;drive74.rapidbatch=launch
    # The running coordinator predates this flag and crosses batch 350 in
    # continue74. New runs can resume any existing batch number in one loop.
    drive74.continuous=sys.argv[1]=='--continuous'
    if drive74.continuous:
        import elastic74,reuse74
        rapid74.Rapid=reuse74.Reuse
        drive74.rapidbatch=elastic74.batch
    drive74.loop(sys.maxsize-1 if drive74.continuous else int(sys.argv[1]))
