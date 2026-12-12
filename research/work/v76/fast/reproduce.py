"""Check or reproduce selected E11 successes on exact White placements."""
import argparse
import gzip
import json
from pathlib import Path
import sys
from multiprocessing import get_context
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from fast import search,verify
from fast.quiet import prepare

def load(f):
    return json.loads(gzip.decompress(f.read_bytes()))
def case(row):
    j,w,t,s,r=row
    p=bytes.fromhex(t['p'])
    if not p.endswith(bytes([w])) or p[:-1].hex()!=source[str(j)][0] or not int(source[str(j)][1],16)>>w&1:
        raise ValueError('not an E11 frontier point')
    b=s.get('lock',-1)
    verify(p,t,s['limit'],b)
    if r:
        fn=prepare if s.get('prepare',b>=0) else search
        d=fn(p,s['limit'],s['budget'],b,s['strategy'])
        if d.get('token')!=t or d['stats']['ticks']!=s['ticks']:raise ValueError('different proof')
    return j,w,t['d'],s['ticks']
if __name__=='__main__':
    par=argparse.ArgumentParser()
    par.add_argument('files',nargs='*',type=Path)
    par.add_argument('-j',type=int,default=2)
    par.add_argument('--regenerate',action='store_true')
    a=par.parse_args();files=a.files or sorted(HERE.glob('extra*.json.gz'))
    source=load(HERE.parents[1]/'v75/results/frontier.json.gz')['nodes']
    jobs=[[*row,a.regenerate]for f in files for row in load(f)]
    if not jobs or len(set((j,w)for j,w,*_ in jobs))!=len(jobs):raise ValueError('empty or duplicated set')
    with get_context('fork').Pool(a.j) as pool:
        result=pool.map(case,jobs,chunksize=1)
    print('verified',len(result),'ticks of successful searches',sum(x[-1]for x in result))
