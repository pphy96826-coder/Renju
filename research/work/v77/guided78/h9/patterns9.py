"""Paired H9 work, with replay of every board. No assumed symmetry in proof checks."""
from pathlib import Path
import sys
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'f10'))
sys.path.insert(0,str(BASE.parent))
from target import *
from spine import Search
from validate import check
from hints import rank
from model import Model
from explore import probes
from fastverify78.run import replay

def start(line):return pos('H8 H9 I9 '+line)
def reflect(x):
    c=x//15+1;r=x%15-1
    return r*15+c if c<15 and r>=0 else -1

def gaps(name='coh002'):
    d=report(name);out=[]
    for f in ['G7','J10']:
        a=start(f+' I8');out.extend(a+bytes([w])for w in d['gaps'][a.hex()])
    return out

def first(q):
    cap=0;t=None
    for d,c,s in [(17,95000,9),(19,290000,12),(19,800000,13)]:
        t,z=query(q,d,c,s);cap+=z
        if t:break
    if not t:
        t,r=solve(q,d=23,cap=750000,mode=5,prep=2)
        cap+=r['ticks']
    return q.hex(),t,cap

def search(q):
    x=Search();result=x.forced(q,0)
    print('result',seq(q),x.visited,x.cost,bool(result),flush=True)
    if result:dump(BASE/('win-'+q.hex()+'.json.gz'),result)
    return q.hex(),x.visited,x.cost,bool(result)

def wave(name):
    rows=[];missing=gaps()
    with mp.get_context('fork').Pool(3)as pool:
        if name=='direct':
            for h,t,c in pool.imap_unordered(first,[q for f in ('G7','J10')for q in [start(f+' I8')+bytes([i])for i in range(225)if i not in start(f+' I8')] if q not in missing]):
                rows.append([h,t,c])
                if len(rows)%50==0:print(len(rows),sum(not t for _,t,_ in rows),flush=True)
                if not t:print('missing',seq(bytes.fromhex(h)),flush=True)
        elif name=='tips':
            rows=list(pool.imap_unordered(search,missing))
        dump(BASE/(name+'.json.gz'),rows)
if __name__=='__main__':wave(sys.argv[1])
