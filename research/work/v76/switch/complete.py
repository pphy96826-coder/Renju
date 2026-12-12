"""Combine exact-board tactical witnesses. Retain only full physical replies."""
from helper import *
from collections import defaultdict
from functools import lru_cache
def board(s):return bytes((15-int(v[1:]))*15+ord(v[0])-65 for v in s.split())
f=frontier()
def check_complete(doc):
    seen=set()
    for j,w,b,groups,d in doc:
        need(all(type(x) is int for x in (j,w,b,d)) and j in f and 0<=w<225 and 0<=b<225 and (j,w,b) not in seen,'bad key')
        seen.add((j,w,b))
        p,m=f[j];a=p+bytes([w,b]);left=ALL&~mask(a);longest=0
        need(m&(1<<w) and b in set(bits(area(a[:-1]))) and len(a)+1<35,'action')
        for t,ws in groups:
            need(ws and all(type(v)is int and 0<=v<225 for v in ws) and len(ws)==len(set(ws))and not mask(ws)&~left,'partition')
            src=bytes.fromhex(t['p'])
            need(src[:-1]==a and src[-1] in ws,'wrong donor')
            verify(src,t,19)
            left^=mask(ws)
            for v in ws:
                q=a+bytes([v])
                result=verify(q,bind(q,t),19)
                longest=max(longest,result['d'])
        need(left==0 and d==longest+2 and d<=35-len(p)-1,'incomplete or horizon')
    return len(doc)
def make(names=()):
    groups=defaultdict(list)
    for j,desc,z in read(ROOT/'extra.json.gz'):
        if z.get('token'):
            w,b,v=board(desc);groups[j,w,b].append([v,z['token']])
    for name in names:
        for j,w,b,v,t in read(ROOT/name):
            if t:groups[j,w,b].append([v,t])
    docs=[]
    for j,w,b,items,h,s in read(ROOT/'project.json.gz'):
        left=int(h,16)
        for v,t in groups[j,w,b]:
            if left>>v&1:
                items.append([t,[v]]);left^=1<<v
        if left:continue
        d=2+max(t['d'] for t,_ in items)
        docs.append([j,w,b,items,d])
        print(j,cells(w),cells(b),d,len(items),flush=True)
    print('verified',check_complete(docs))
    write(ROOT/('extended.json.gz' if names else 'full.json.gz'),docs)
if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='--check':
        print('verified',check_complete(read(ROOT/'full.json.gz')))
    else:make(sys.argv[1:])
