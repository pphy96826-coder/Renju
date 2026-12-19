"""Read-only working-set detail for the local dashboard. No proof decisions.
SPDX-License-Identifier: GPL-3.0-only
"""
import json
import reuse_status
from functools import lru_cache
from queue33 import rows

@lru_cache(256)
def counts(path,version):
    data=list(rows(path))
    return len(data),sum(r.get('result')=='SAFE' and r.get('verified_nodes',0)>0 for r in data)

def snapshot(d,t):
    goals=d/('gaps-live.txt' if t==33 else 'gaps-%d.txt'%t)
    if not goals.is_file():return
    active={q for q in goals.read_text().splitlines()if q}
    recent=[];records=[];last=0
    for f in d.glob('r%d*/pieces/trials.jsonl'%t):
        todo=f.parent.parent/'queued.txt'
        if not todo.is_file():continue
        stat=f.stat()
        returned,accepted=counts(f,(stat.st_mtime_ns,stat.st_size))
        recent.append(dict(time=int(stat.st_mtime),total=len(todo.read_text().splitlines()),done=returned,accepted=accepted))
    for p in sorted(d.glob('forest%d*/plan.json'%t),key=lambda p:p.stat().st_mtime,reverse=True):
        if not active:break
        for row in json.loads(p.read_text()):
            if row['head']not in active:continue
            active.remove(row['head']);stamp=int(p.stat().st_mtime)
            last=max(last,stamp)
            if row['plan']!='join':
                records.append(dict(head=row['head'],white=None,leaves=None,time=stamp));continue
            leaves=row['leaves']
            records.append(dict(head=row['head'],white=row['white'],leaves=len(leaves),time=stamp,
                                sample=leaves[0]if leaves else ''))
    records+= [dict(head=h,white=None,leaves=None,time=None)for h in sorted(active)]
    records.sort(key=lambda r:(r['leaves']if r['leaves']is not None else 999999,r['head']))
    recent.sort(key=lambda r:r['time'],reverse=True)
    return dict(end=t,updated=last,items=records,recent=recent[0]if recent else None)
def fill(d,x):
    try:x['deep']=[s for t in (31,33) if (s:=snapshot(d,t))]
    except (OSError,ValueError,KeyError,TypeError):
        # This optional view must never obstruct certificate replay.
        x['deep']=[]

    reuse_status.fill(d,x)
