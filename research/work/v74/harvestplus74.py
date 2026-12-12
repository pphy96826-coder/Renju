"""Bottom-up acceptance of independently proposed moves for known unresolved parents."""
from drive74 import *
tested=set()
def patch(f,u,book):
    eligible=[]
    for path in sorted((D74/'src').glob('plans[0-9][0-9][0-9].json')):
        for h,n,actions in read(path):
            key=(path.name,h,actions[-1][1])
            if key in tested:continue
            k=rt(bytes.fromhex(h))
            if k in f.trees or k not in book:continue
            eligible.append((-n,key,actions))
    stats=Counter()
    for _,key,actions in sorted(eligible)[:14]:
        tested.add(key)
        for h,b,kind in actions:
            p=bytes.fromhex(h);k=rt(p)
            if k in f.trees or u.lookup(p):continue
            if len(p)%2 or p[0]!=112 or len(p)>32 or b in p or b>=225:continue
            pin=u.pins.get(board(p))
            if pin and pin[0]!=b:continue
            if kind=='direct':
                z=checked(p,mode=2,locked=b,budget=100000)
                if z['status']=='WIN':f.trees[k]=Short(z['token']);stats['short']+=1;continue
            x=step(u,p,b)
            if not x:continue
            if x.get('terminal'):f.trees[k]=('t',b);continue
            a=p+bytes([b]);ws=x['ws'];prior=f.rank.get(rt(a),[])[:8]
            require(len(ws)==8 and prior==ws[:len(prior)],'changed order')
            f.rank[rt(a)]=ws
            left=[]
            for w in x['miss']:
                q=a+bytes([w]);z=checked(q,mode=2,budget=35000)
                locked=u.pins.get(board(q))
                if z['status']=='WIN' and (not locked or z['b']==locked[0]):
                    f.trees[rt(q)]=Short(z['token']);stats['short']+=1
                else:left.append(w)
            offer74(book,a,ws,13,left);print("HARVEST",h,b,ws,left,flush=True)
            if not left:
                t=graft(u,p,b,ws);require(t,'missing graft');f.trees[k]=t;stats['join']+=1
            else:stats['partial']+=1
    if eligible:print('BOTTOM_UP',len(eligible),dict(stats),flush=True)
