"""Finite-board D4 plus integer translations. Matching generates suggestions only."""
from collections import defaultdict,Counter
from functools import lru_cache
from transfer50 import D4,REV,move
def delta(a,b):return a%15-b%15,a//15-b//15
def shift(a,x,y):
    if a is None or not 0<=a<225:return None
    i=a%15+x;j=a//15+y
    return j*15+i if 0<=i<15 and 0<=j<15 else None
def forward(v,tr):
    i,x,y=tr
    return shift(D4[i][v],x,y) if type(v)==int and 0<=v<225 else None
def backward(v,tr):
    i,x,y=tr;a=shift(v,-x,-y)
    return D4[REV[i]][a] if a is not None else None
def kind(tr):
    i,x,y=tr
    if i==0:return 'translate' if x or y else 'identity'
    if i<4:return 'rotate'
    return 'reflect'
def normalized(bs):
    x=min(v%15 for v in bs);y=min(bs)//15
    return bytes(sorted(v-15*y-x for v in bs)),x,y
def around(v,c,r):
    x,y=delta(v,c)
    if max(abs(x),abs(y))<=r:return (y+r)*(2*r+1)+x+r
def patch(bs,ws,c,r):
    u=[v for b in bs if (v:=around(b,c,r)) is not None]
    if len(u)<3:return
    w=[v for b in ws if (v:=around(b,c,r)) is not None]
    if len(w)<2:return
    return r,bytes(sorted(u)),bytes(sorted(w))
def views(q):
    for i,t in enumerate(D4):
        bs=q[::2].translate(t);ws=q[1::2].translate(t);c=t[q[-1]]
        yield i,bs,ws,c
def required_patches(targets):
    return {k for q in targets for _,bs,ws,c in views(q) for r in [3,2] if (k:=patch(bs,ws,c,r))}
class Book:
    def __init__(self,trees,targets):
        self.black=defaultdict(list);self.local=defaultdict(dict)
        want=required_patches(targets);self.hits=0
        for key,t in trees.items():
            h,raw=key;bs,ws=raw.split(b'\xff')
            if len(bs)!=len(ws) or not bs:continue
            shape,x,y=normalized(bs)
            self.black[shape].append((x,y,ws,t,key))
            if t[0]!='g' or len(bs)<3:continue
            m=move(t)
            for c in ws:
                for r in [3,2]:
                    if around(m,c,r) is None:continue
                    k=patch(bs,ws,c,r)
                    if k not in want:continue
                    self.hits+=1;slot=self.local[k];action=delta(m,c)
                    if len(slot)<10 and action not in slot:slot[action]=(c,t,key)
    def propose(self,q,maxn=6):
        records=[];count=len(q)//2
        def add(mode,tr,t,key,cost):
            if tr==(0,0,0):return
            b=backward(move(t),tr)
            if b is None or b in q:return
            if mode.startswith('patch'):
                # Exact window matches have no authority outside their local area.
                if key[1].count(b'\xff')!=1:return
            records.append(((cost,t[0]!='g',abs(len(key[1])-(len(q)+1)),tr[0],b,key),mode,tr,b,t,key))
        for i,bs,ws,c in views(q):
            shape,x,y=normalized(bs)
            for ox,oy,v,t,key in self.black.get(shape,()):
                tr=(i,ox-x,oy-y)
                if not tr[1] and not tr[2]:continue
                common=0
                for u in ws:
                    if (m:=shift(u,ox-x,oy-y)) is not None and m in v:common+=1
                if common==count:add('exact',tr,t,key,0)
                elif common==count-1 and count>=3:add('one',tr,t,key,1)
            for r in [3,2]:
                k=patch(bs,ws,c,r)
                if not k:continue
                for src,t,key in self.local.get(k,{}).values():
                    tr=(i,*delta(src,c))
                    if tr[1] or tr[2]:add('patch'+str(2*r+1),tr,t,key,2 if r==3 else 3)
        seen=set();out=[]
        for _,mode,tr,b,t,key in sorted(records,key=lambda row:row[0]):
            if b in seen:continue
            seen.add(b);out.append((mode,tr,b,t,key))
            if len(out)==maxn:break
        return out
def tests():
    for i in range(8):
        for dx,dy in [(0,0),(-3,4),(1,-1),(7,9),(-14,-14)]:
            tr=(i,dx,dy);used=set()
            for k in range(225):
                a=forward(k,tr)
                if a is not None:
                    assert a not in used and backward(a,tr)==k;used.add(a)
            assert len(used)==(15-abs(dx))*(15-abs(dy))
    assert shift(14,1,0) is None and shift(15,-1,0) is None
    assert all(backward(x,(7,1,-1))==forward(x,(7,1,-1)) for x in range(225))
    assert forward(112,(7,1,-1))==98 and forward(97,(7,1,-1))==97
if __name__=='__main__':tests()
