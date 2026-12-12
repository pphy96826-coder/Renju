"""Replay proposals only on the target's actual rank. Never infer coverage from a neighbouring board."""
from drive74 import *
tested=set()
def transfer(f,u,book):
    file=D74/'src'/'recommend74.json'
    if not file.exists():return
    for row in read(file):
        h,b=row[:2]
        p=bytes.fromhex(h);a=p+bytes([b]);k=rt(p)
        if a in tested or k in f.trees or k not in book:continue
        if not 4<=len(p)<=32 or len(p)%2 or len(set(a))!=len(a) or max(a)>=225 or p[0]!=112:continue
        if board(p) in u.pins and u.pins[board(p)][0]!=b:continue
        tested.add(a)
        d=step(u,p,b)
        if not d or d.get('terminal'):continue
        ws=d['ws'];ka=rt(a);old=f.rank.get(ka,[])[:8]
        require(len(ws)==8 and ws[:len(old)]==old,'order conflict')
        f.rank[ka]=ws
        resolved=[];left=[]
        for w in d['miss']:
            q=a+bytes([w]);z=checked(q,budget=100000,mode=2,limit=10)
            pin=u.pins.get(board(q))
            if z['status']=='WIN' and (not pin or pin[0]==z['b']):
                f.trees[rt(q)]=Short(z['token']);resolved.append(z['token'])
            else:left.append(w)
        print('DONOR_TRANSFER',p.hex(),b,ws,'new_short',len(resolved),'left',left,flush=True)
        atomic(D74/('transfer-'+a.hex()+'.json'),dict(p=p.hex(),b=b,ws=ws,short=resolved,left=left))
        offer74(book,a,ws,11,left)
        if not left:
            t=graft(u,p,b,ws);require(t,'uncertified donor');f.trees[k]=t
