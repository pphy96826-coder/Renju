"""Exact two-axis fingerprints through a proposed move. Outside geometry only ranks donors."""
from collections import defaultdict,Counter
from functools import lru_cache
from affine51 import shift,delta,forward,backward,D4
from transfer50 import move
AXES=((1,0),(0,1),(1,1),(1,-1))
RAYS=tuple(tuple(bytes(225 if (z:=shift(b,k*dx,k*dy)) is None else z for k in range(-4,5)) for dx,dy in AXES) for b in range(225))
def palette(bs,ws):
    x=bytearray(256);x[225]=3
    for v in bs:x[v]=1
    for v in ws:x[v]=2
    return bytes(x)
@lru_cache(maxsize=25000)
def lane(s):
    # A five containing the proposed move can neither cross an edge nor contain opposing stones.
    pressure=0
    for j in range(5):
        part=s[j:j+5]
        if 3 in part:continue
        nb=part.count(1);nw=part.count(2)
        if not nw and nb>=2:pressure=max(pressure,nb*3)
        if not nb and nw>=2:pressure=max(pressure,nw*3-1)
    return pressure,s.count(1)+s.count(2)
def crosses(b,colors):
    a=[]
    for d,ray in enumerate(RAYS[b]):
        s=ray.translate(colors);u,n=lane(s)
        if n:a.append((d,s,u,n))
    for j,(d,s,u,n) in enumerate(a):
        for e,t,v,m in a[j+1:]:
            if max(u,v) and n+m>=3:
                yield (d,s,e,t),n+m,u+v
def footprints(bs,ws,m):
    # A 9x9 advisory context. It never controls legal replies or proof reuse.
    masks=[]
    for side in (bs,ws):
        mask=0
        for a in side:
            x,y=delta(a,m)
            if max(abs(x),abs(y))<=4:mask|=1<<((y+4)*9+x+4)
        masks.append(mask)
    return tuple(masks)
def pivots(bs,ws):
    # A live five with two supporting stones must put the move on a shared ray.
    freq=Counter()
    for v in bs+ws:
        for ray in RAYS[v]:freq.update(ray)
    return [b for b,n in freq.items() if n>=3 and b<225 and b not in bs and b not in ws]
class Lines:
    def __init__(self,trees,targets):
        self.black={};self.local=defaultdict(dict);self.hits=0;self.ignored={}
        for k,t in trees.items():
            if t[0]!='g':continue
            bs,ws=k[1].split(b'\xff');m=move(t);colors=palette(bs,ws);near=None
            for cross,n,force in crosses(m,colors):
                if near is None:near=footprints(bs,ws,m)
                self.hits+=1;tab=self.local[cross]
                if near in tab:
                    ent=tab[near];ent[0]+=1
                    if len(k[1])<len(ent[2][1]):ent[1:]=t,k
                elif len(tab)<25:tab[near]=[1,t,k]
    def propose(self,q,maxn=5):
        excluded=self.ignored.get(q,frozenset())
        bs,ws=q[::2],q[1::2];anchors=[b for b in pivots(bs,ws) if b not in excluded]
        votes=Counter();best={}
        for i,r in enumerate(D4):
            black=bs.translate(r);white=ws.translate(r);colors=palette(black,white)
            for b in anchors:
                c=r[b];near=None
                for cross,n,force in crosses(c,colors):
                    slots=self.local.get(cross)
                    if not slots:continue
                    if near is None:near=footprints(black,white,c)
                    x,y=near
                    for (u,v),(amount,t,key) in slots.items():
                        tr=(i,*delta(move(t),c))
                        if tr==(0,0,0):continue
                        common=(x&u).bit_count()+(y&v).bit_count()
                        diff=(x^u).bit_count()+(y^v).bit_count()
                        conflicts=(x&v).bit_count()+(y&u).bit_count()
                        score=5*common+force*2+n*2-2*diff-6*conflicts-min(8,abs(len(key[1])-len(q)-1))
                        if score<12:continue
                        votes[b]+=min(6,amount)
                        if b not in best or best[b][0]<score:
                            best[b]=(score,('cross',tr,b,t,(key[0],key[1],cross[0],cross[2],n,force,common,diff)))
        order=sorted(best,key=lambda b:(-best[b][0]-min(9,votes[b].bit_length()),b))
        return [best[b][1] for b in order[:maxn]]
def tests52():
    assert lane(bytes([0,0,3,1,0,1,3,0,0]))[0]==0
    assert lane(bytes([0,0,0,1,0,1,0,0,0]))[0]==6
    assert lane(bytes([0,2,2,2,0,0,0,0,0]))[0]==8
    assert lane(bytes([0,0,1,2,0,1,0,0,0]))[0]==0
    bs=bytes([111,110,113]);ws=bytes([97,127])
    for i,r in enumerate(D4):
        for dx,dy in ((0,0),(1,-2),(-3,3)):
            tr=(i,dx,dy);center=forward(112,tr)
            src=bytes(forward(x,tr) for x in bs);opp=bytes(forward(x,tr) for x in ws)
            code=palette(src,opp)
            assert center in pivots(src,opp)
            assert any(n==5 and u==14 for _,n,u in crosses(center,code))
    assert RAYS[14][0][-4:]==bytes([225]*4)
    assert RAYS[15][0][:4]==bytes([225]*4)

