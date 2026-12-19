"""Build missing White-through-33 witnesses for distinct K7 Black ninths.
All leaves belong to existing exact plans. Each published root has been replayed
individually. The receiving side checks the full proof again before publication.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse, copy, io, json, os, time
from collections import ChainMap, Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path as P
from h9_fetch import read, Shared, Catalog, emit, Replay, need, valid, encode, parsed
from h9_spool import replay_plan
from h9_resources import safe_jobs

def materialize(base,plan,q,path,floor):
    need(plan.price==0 and plan.possible and safe_jobs(1,floor)[0], 'open goal or insufficient headroom')
    # No shared mutable proof state. The catalogue and immutable plans are read-only.
    g=copy.copy(base)
    g.true=ChainMap({},base.true)
    g.counts=Counter()
    accepted=[]
    g.after_check=accepted.append
    with Replay() as judge:
        replay_plan(g,plan,q,judge,path,io.StringIO())
    # Require the replayer's own result in the actual board orientation.
    need(len(accepted)==1 and accepted[0]['head']==encode(q),'misbound replay')
    return accepted[0]

def run(labels,jobs,reserve):
    need(0<jobs<=16 and len(set(labels))==len(labels) and all(t.isalnum()for t in labels),'flags')
    groups={tag:read('req'+tag+'.json')for tag in labels}
    heads=[q for qs in groups.values() for q in qs]
    base=Shared(33)
    need(0<len(heads)<=217 and len({base.k(h)for h in heads})==len(heads),'overlapping goals')
    prefix=parsed('H8 H9 K8 I8 J7 I6 I9 K7')
    need(all(len(h)==9 and h[:-1]==prefix and valid(h)for h in heads),'bad scope')
    def folders(pattern):return sorted(p.parent for p in P('.').glob(pattern+'/summary.json'))
    Catalog().snapshot(base,folders('m[0-9]*h9*'),folders('mainH9*')+folders('main[0-9]*c*')+folders('pressure*/join*'),heads)
    plans={q:base.choose(q)for q in heads}
    need(all(not p.price for p in plans.values()),'missing witness')
    count=safe_jobs(jobs,reserve)[0]
    need(count>0,'no headroom')
    paths={tag:P('pkg'+tag)for tag in labels}
    pending={tag:[] for tag in labels}
    for d in paths.values():d.mkdir()
    with ThreadPoolExecutor(count)as pool:
        tasks={pool.submit(materialize,base,plans[q],q,paths[tag],reserve):(tag,q)
               for tag,qs in groups.items()for q in qs}
        for f in as_completed(tasks):
            tag,q=tasks[f];r=f.result()
            need(r['result']=='SAFE'and r['through']==33 and r['verified_nodes']>0 and r['head']==encode(q),'incomplete replay')
            batch=pending[tag];batch.append(r)
            if len(batch)==len(groups[tag]):
                d=paths[tag]
                with (d/'trials.jsonl').open('x')as log:
                    for rec in batch:print(json.dumps(rec,separators=(',',':')),file=log)
                    log.flush();os.fsync(log.fileno())
                s=dict(count=len(batch),size=sum(P(v['certificate']).stat().st_size for v in batch),
                       nodes=sum(v['verified_nodes']for v in batch))
                emit(d/'summary.json',s)
                print('SEALED',tag,s,flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('groups',nargs='+')
    a.add_argument('--jobs',type=int,default=10)
    a.add_argument('--reserve',type=int,default=63500000000)
    opts=a.parse_args()
    run(opts.groups,opts.jobs,opts.reserve)
