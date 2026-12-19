"""Transfer a verified sibling's move ordering by swapping the last Black
stone with an empty cell. May cross an edge. No cell or reply is dropped.
SPDX-License-Identifier: GPL-3.0-only
"""
import json
from collections import Counter
from defense import need,parsed
from queue33 import rows
from harvest import legal
from forest import Forest

def projection(s,z):
    need(len(s)>=3 and len(s)%2 and s[:-1]==z[:-1] and s!=z
         and legal(s) and legal(z),'different parents or illegal sibling')
    a,b=s[-1],z[-1]
    perm=list(range(225))
    perm[a],perm[b]=b,a
    need(tuple(perm[p]for p in s)==z,'parent changed')
    return bytes(perm)

def distance(a,b):
    return max(abs(a%15-b%15),abs(a//15-b//15))

def rays(p,others):
    # Only used to rank sources. Keep the actual 15 x 15 geometry, no wrap.
    x,y=p%15,p//15
    out=set()
    for v in others:
        a,b=v%15-x,v//15-y
        if max(abs(a),abs(b))>5:continue
        if not a or not b or abs(a)==abs(b):out.add((v,(a>0)-(a<0),(b>0)-(b<0)))
    return out

def score(s,z,n):
    a,b=s[-1],z[-1];parent=s[:-1]
    mismatch=len(rays(a,parent)^rays(b,parent))
    # Prefer a distant irrelevant stone to a nearby stone participating in
    # a different threat. Size breaks ties to reduce export and replay work.
    return (2*mismatch+distance(a,b),n,s)

def select(d,t,path,skip,history,cap,rank=0):
    requested=[parsed(h) for h in path.read_text().splitlines() if h.strip()]
    need(t in (31,33) and rank>=0 and all(len(q)%2 and 5<=len(q)<=t-8 and legal(q)
        for q in requested),'invalid target history')
    parents={h[:-1] for h in requested}
    candidates={p:[p+(b,) for b in range(225) if b not in p and legal(p+(b,))] for p in parents}
    goals=[s for options in candidates.values()for s in options]
    if not history:
        history=[p.parent for pat in (f'*{t}*/trials.jsonl',f'*{t}*/pieces/trials.jsonl',
            'ce*/trials.jsonl')for p in sorted(d.glob(pat))]
    state=Forest(t)
    state.collect(sorted(d.glob(f'p{t}*')),history,goals,[],True)
    used={state.k(parsed(r['head'])) for f in skip for r in rows(f/'trials.jsonl')if r.get('through')==t}
    work=[];stats=Counter()
    for z in requested:
        k=state.k(z)
        if k in used or k in state.true:
            stats['known']+=1;continue
        used.add(k);offers=[]
        for s in candidates[z[:-1]]:
            entry=state.true.get(state.k(s))
            if entry is None:continue
            n,kind,h,info=entry
            if n>cap or (kind=='saved' and info.get('result')!='SAFE'):continue
            offers.append((score(s,z,n),n,s))
        offers.sort()
        if rank>=len(offers):stats['unavailable']+=1;continue
        _,n,s=offers[rank]
        work.append((n,s,z));stats['sibling']+=1
    return state,sorted(work),dict(stats)
