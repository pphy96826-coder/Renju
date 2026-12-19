"""Merge pinned, previously replayed counterexample indices for scheduling.
Only original tactical leaves survive a restart. Reconstruct every join.
New proof files are replayed normally. A cache is never a proof.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,json,hashlib,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from attack_graph import Graph,bounded_replays
from attack_check import init
from check import cell
from defense import need,atomic
from queue33 import rows
from harvest import legal

COORDS={cell(w):w for w in range(225)}
def read(path):
    idx=(path/'index.jsonl').read_bytes()
    meta=(path/'graph.json').read_bytes()
    fp=hashlib.sha256(hashlib.sha256(idx).digest()+hashlib.sha256(meta).digest()).hexdigest()
    return fp,idx,meta

def load(g,path,pin):
    fp,idx,meta=read(path)
    need(fp==pin,'unrecognized attack snapshot')
    params=json.loads(meta)
    parents=set(params['open'])|set(params['full'])
    need(len(parents)==params['white_positions'],'snapshot parent count')
    for s in parents:
        h=tuple(COORDS[w]for w in s.split())
        need(len(h)%2==1 and legal(h),'snapshot parent history')
        g.parents[len(h)].add(h)
    n=0
    for raw in idx.splitlines():
        state=json.loads(raw)
        if state['token']is None:continue
        h=tuple(COORDS[w]for w in state['head'].split())
        token=state['token'];b=COORDS[state['attack']];t=state['through']
        need(h and h[0]==112 and len(h)%2==0 and len(h)==len(set(h)) and b not in h
             and type(t)is int and len(h)<t<=33 and t%2 and len(bytes.fromhex(token))==32
             and h[:-1]in g.parents[len(h)-1],'invalid leaf in snapshot')
        g.install(h,t,b,token);n+=1
    need(idx.count(b'\n')==params['unique'],'snapshot index count')
    return n

def run(dest,bases,extra,engine,jobs):
    need(not dest.exists(),'refusing to overwrite a graph')
    g=Graph();begin=time.perf_counter()
    def stamp():return round(time.perf_counter()-begin,3)
    checks=[]
    for path,pin in bases:
        n=load(g,Path(path),pin)
        checks.append(dict(pin=pin,leaves=n))
        print('loaded',n,len(g.nodes),stamp(),flush=True)
    added=0
    if extra:
        need(all((f/'trials.jsonl').is_file()for f in extra),'missing evidence')
        work=[(f,r)for f in extra for r in rows(f/'trials.jsonl')]
        with ProcessPoolExecutor(max_workers=jobs,initializer=init,initargs=(engine,))as p:
            for h,wins in bounded_replays(p,work):
                g.add(h,wins);added+=len(wins)
        print('new checks',added,stamp(),flush=True)
    g.seal()
    print('sealed',len(g.complete),len(g.nodes),stamp(),flush=True)
    stats=g.emit(dest)
    pin=read(dest)[0]
    info=dict(bases=checks,added=added,unique=stats['unique'],complete=len(g.complete),
              seconds=stamp(),pin=pin)
    atomic(dest/'origin.json',json.dumps(info,sort_keys=True).encode())
    print('done',info,flush=True)
    return info
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path)
    p.add_argument('--base',nargs=2,action='append',metavar=('INDEX','PIN'))
    p.add_argument('--more',nargs='+',type=Path,default=[])
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    p.add_argument('--jobs',type=int,default=8);p.add_argument('--pin',action='store_true')
    a=p.parse_args()
    if a.pin:print(read(a.destination)[0])
    else:
        need(a.base,'expected a pinned base')
        run(a.destination,a.base,a.more,a.engine,a.jobs)
