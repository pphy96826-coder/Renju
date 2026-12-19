"""Display-only view. No status file can be read as evidence by a verifier.
SPDX-License-Identifier: GPL-3.0-only
"""
import json
from pathlib import Path
from functools import lru_cache
from check import cell,symmetry
from defense import need,parsed,encode
from attack_keys import address
from join33 import rebind
from book_probe import allowed,bands

def orient(h,q):
    need(len(h)==len(q)+1 and address(h[:-1])==address(q),'unrelated prefix')
    w=symmetry(h[-1],rebind(h[:-1],q))
    need(w not in q and address(q+(w,))==address(h),'wrong orientation')
    return cell(w)

@lru_cache(3)
def book_table(folder,source,stamp):
    heads=[parsed(x)for x in source.read_text().splitlines()if x]
    need(len(heads)==20 and len({address(q)for q in heads})==20,'unexpected sample')
    need(all(len(q)==5 and q[:3]==parsed('H8 H9 I9')for q in heads),'unrelated sample')
    masks={t:bands(folder/'survivors.txt',t)for t in (31,33)}
    rows=[]
    for q in heads:
        if not all(address(q) in tab for tab in masks.values()):return None
        vals=[allowed(q,masks[t]) for t in (31,33)]
        need(vals[1]<=vals[0],'horizons reversed')
        rows.append(dict(white=cell(q[3]),black=cell(q[4]),
                         moves=[[cell(x) for x in sorted(v)]for v in vals]))
    return dict(rows=rows,time=stamp//1000000000,total=220*len(rows))

@lru_cache(6)
def proposals(path,stamp):
    grouped={}
    for row in json.loads(path.read_bytes()):
        h=parsed(row['source']);q=parsed(row['head'])
        w=orient(h,q)
        need(w==row['white'],'source mismatch')
        group=(address(h),frozenset(address(parsed(a))for a in row['leaves']))
        grouped.setdefault(group,[]).append((row['head'],w))
    return [(len(tasks),entries)for (_,tasks),entries in grouped.items()if len(entries)>1 and tasks]

def overlap(d,t,active):
    choices=sorted(d.glob('options%d*/plan.json'%t),key=lambda p:p.stat().st_mtime_ns,reverse=True)
    if not choices:return []
    p=choices[0];stamp=p.stat().st_mtime_ns
    shared=[]
    for n,items in proposals(p,stamp):
        group=[dict(head=h,white=w) for h,w in items if h in active]
        if len({x['head'] for x in group})>=2:shared.append(dict(count=n,branches=group,time=stamp//1000000000))
    return sorted(shared,key=lambda e:e['count'])[:3]

def extra(d,x):
    src=d/'w4att.txt'
    if src.is_file():
        pinned=[f for f in d.glob('delta*/delta.json') if (f.parent/'ready.view').is_file()]
        graphs=sorted([*pinned,*d.glob('graph20*/origin.json')],key=lambda f:f.stat().st_mtime_ns,reverse=True)
        for pin in graphs[:2]:
            if not (pin.parent/'survivors.txt').is_file():continue
            info=book_table(pin.parent,src,pin.stat().st_mtime_ns)
            if info:
                x['oldbook']=info;break
    for report in x.get('deep',[]):
        report['overlap']=overlap(d,report['end'],{u['head']for u in report['items']})

def fill(d,x):
    try:extra(d,x)
    except (OSError,ValueError,KeyError,TypeError,StopIteration,IndexError):
        # Missing optional diagnostics must not interrupt a running proof.
        x.pop('oldbook',None)
if __name__=='__main__':
    import sys
    result={};extra(Path(sys.argv[1]),result)
    print([sum(len(r['moves'][i])for r in result['oldbook']['rows'])for i in range(2)])
