"""Native ranking on the target first. Donor moves never inherit the source certificate."""
from drive74 import *
F10=bytes.fromhex('705072428034')
choices=[(F10+bytes.fromhex('5e64716f'),158),(F10+bytes.fromhex('5e64'),142)]
def transfer(f,u,book):
    for p,b in choices:
        k=rt(p)
        if k in f.trees or b in book.get(k,{}) or rt(F10) in f.trees:continue
        if board(p) in u.pins or b in p:continue
        d=step(u,p,b)
        if not d or d.get('terminal'):continue
        a=p+bytes([b]);ws=d['ws'];ka=rt(a)
        old=f.rank.get(ka,[])[:8]
        require(len(ws)==8 and ws[:len(old)]==old,'changed donor order')
        f.rank[ka]=ws
        resolved=[];left=[]
        for w in d['miss']:
            q=a+bytes([w]);z=checked(q,budget=100000,mode=2,limit=10,hint=144 if b==158 and w==173 else -1)
            pin=u.pins.get(board(q))
            if z['status']=='WIN' and (not pin or pin[0]==z['b']):
                f.trees[rt(q)]=Short(z['token']);resolved.append(z['token'])
            else:left.append(w)
        print('DONOR_TRANSFER',p.hex(),b,ws,'new_short',len(resolved),'left',left,flush=True)
        atomic(D74/('transfer-'+a.hex()+'.json'),dict(p=p.hex(),b=b,ws=ws,short=resolved,left=left))
        offer74(book,a,ws,11,left)
        if not left:
            t=graft(u,p,b,ws);require(t,'uncertified donor');f.trees[k]=t
