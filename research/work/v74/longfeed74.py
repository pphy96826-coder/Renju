"""Validate all deep estimates at matching target boards before using as hints."""
from drive74 import *
import branch74
reviewed=set();prior={};rating={};hints={};last={}
def absorb(f,book,u,i):
    folders=sorted([s.name for s in D74.glob('deep[0-9]*') if s.name[4:].isdigit()],key=lambda s:int(s[4:]))
    for folder in ['long']+folders:
        path=D74/folder/'scores.json'
        if path.is_file():integrate(f,book,u,i,path)
def integrate(f,book,u,i,path):
    d=read(path)
    require(d['profile']==ident8() and d['ms']==5100,'invalid reevaluation')
    for row in d['rows']:
        p=bytes.fromhex(row['p']);k=rt(p)
        if len(p)%2:continue
        if p in reviewed or k in f.trees or not row['opts']:continue
        require(board(p) not in u.pins,'pinned lookback')
        reviewed.add(p)
        considered=[]
        for v in row['opts']:
            b=v['b'];ws=v['ws'];scores=v['scores']
            require(len(ws)==len(set(ws))==len(scores)==8 and all(x['ms']==5100 for x in scores),'missing value')
            floor=min(x['rate'] for x in scores)
            require(floor==v['floor'] and all(0<=x['rate']<=1 for x in scores),'minimum')
            a=p+bytes([b])
            if not check_action(u.r,p,b) or u.rank8(p,b)!=ws:continue
            before=f.rank.get(rt(a),[])[:8]
            require(ws[:len(before)]==before,'late rerank')
            f.rank[rt(a)]=ws
            rating[k,b]=(floor,i,5100)
            if b==row.get('old') or floor<.5:continue
            after=[(a+bytes([w]),score) for w,score in zip(ws,scores)]
            miss=[q[-1] for q,x in after if not u.lookup(q)]
            price=sum(1+max(0,min(45,score(x)))*.014 for q,x in after if not u.lookup(q))
            considered.append((-floor,price,b,ws,miss,after))
        for neg,cost,b,ws,miss,after in sorted(considered)[:2]:
            a=p+bytes([b]);offer74(book,a,ws,min(45,cost),miss)
            for q,x in after:
                j=rt(q)
                if j not in f.trees and x['move'] not in q:
                    hints[j]=x['move']
            if p not in prior:prior[p]=(b,ws)
        print('DEEP',p.hex(),[(b,round(-m,4),len(g)) for m,_,b,ws,g,child in sorted(considered)[:2]],flush=True)
    # Never let a later quick probe overwrite the long-budget values.
    for (k,b),estimate in rating.items():branch74.floors[k][b]=estimate

def targets(f,below,i,jobs):
    extra=[]
    for h in ['706162546f717e5181525055538c7f806c6e8f9f9dab']:
        q=bytes.fromhex(h)
        if not below.get(h[:8]) or rt(q) in f.trees or i-last.get(q,-5)<4:continue
        if any(h.startswith(r) and not v for r,v in below.items()):continue
        extra.append((q,24))
    for p,(b,ws) in list(prior.items()):
        if not below.get(p[:4].hex()) or rt(p) in f.trees:continue
        if any(p.hex().startswith(h) and not v for h,v in below.items()):continue
        for w in ws:
            q=p+bytes([b,w])
            if rt(q) in f.trees or i-last.get(q,-6)<6:continue
            extra.append((q,14))
    new={}
    for q,sec in extra:
        k=rt(q)
        if k in new or k in jobs:continue
        new[k]=(q,sec);last[q]=i
        if len(new)>=24:break
    return new
