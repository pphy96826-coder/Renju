"""Rapfi guidance only. Certificate acceptance is separate and exhaustive."""
import sys,os
from pathlib import Path
from multiprocessing.util import Finalize
P=Path(os.environ.get('RENJU_ENGINE_PATH',Path(__file__).resolve().parents[2]/'engine'))
from rapfi_h8_bench_bridge import Deep
from cascade import *
def begin():
    global evaluator
    evaluator=Deep(P/'rapfi-hard-engine/pbrain-rapfi')
    Finalize(None,evaluator.close,exitpriority=3)
def grade(task):
    q,width,ms,cap=task
    rows=evaluator.query(q,width,ms,cap)
    return q.hex(),[[a['move'],a['eval'],a['depth'],a['pv'][:14]]for a in rows if a['move']not in q]
def targets(d):
    jobs={}
    for q in dependencies(d):
        if must(q)<0:jobs[q]=(q,7,1900,300000)
    for q in ordered(d):
        if must(q)<0:jobs[q]=(q,4,900,135000)
    z=pos('H8 G9 G7 I9 F7')
    for w in d['left'].get(z.hex(),[]):
        q=z+bytes([w]);jobs[q]=(q,6,1600,270000)
    return jobs
if __name__=='__main__':
    d=report(sys.argv[1]);jobs=targets(d);t=time.monotonic()
    print(len(jobs),flush=True)
    with mp.get_context('fork').Pool(int(sys.argv[2]),initializer=begin)as pool:
        out={}
        for h,rows in pool.imap_unordered(grade,jobs.values()):
            out[h]=rows
            if len(out)%100==0:print('ranked',len(out),time.monotonic()-t,flush=True)
        pool.close();pool.join()
    dump(OUT/(sys.argv[3]+'.json.gz'),out)
    print('done',len(out),time.monotonic()-t,flush=True)
