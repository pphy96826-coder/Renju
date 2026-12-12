"""Immutable bit-set geometry for move hints. No modification to the verifier or its aliases."""
from index45 import *
from functools import lru_cache
from finish import FIVE
FIVE=tuple(FIVE)
MOTIFS=[]
for u in range(225):
    x,y=u%15,u//15
    for dx,dy in ((1,0),(0,1),(1,1),(1,-1)):
        if not(0<=x+dx*5<15 and 0<=y+dy*5<15):continue
        step=dx+dy*15;v=u+5*step
        field=sum(1<<(u+i*step) for i in range(1,5));tips=(1<<u)|(1<<v)
        MOTIFS.append((field,tips,u,v))
MOTIFS=tuple(MOTIFS)
AREA=tuple(bits(m for m in range(225) if V.in_area(m,[n])) for n in range(226))
def colors(p):return bits(p[::2]),bits(p[1::2])
@lru_cache(maxsize=24000)
def ends(B,W):
    out=0
    for line,flank in FIVE:
        if W&line or B&flank:continue
        need=line&~B
        if need.bit_count()==1:out|=need
    return tuple(points(out))
@lru_cache(maxsize=24000)
def motifs(B,W):
    z=[]
    for core,tips,l,r in MOTIFS:
        if (B|W)&tips or W&core:continue
        extra=core&~B
        if extra.bit_count()==1:z.append((extra.bit_length()-1,l,r))
    return tuple(sorted(z))
def fives(p):return list(ends(*colors(p)))
def shapes(p):
    if len(p)%2!=1:raise ValueError('expected White')
    return list(motifs(*colors(p)))
@lru_cache(maxsize=36000)
def reach(p):
    if not p:return 0
    return reach(p[:-1])|AREA[p[-1]]
def inside(m,p):
    if not isinstance(p,bytes) or not 0<=m<225:return V.in_area(m,p)
    return bool(reach(p)>>m&1)
def starts(p):
    # A cached end list must never be extended by non-winning pattern moves.
    B,W=colors(p)
    return list(ends(B,W))+[b for b,l,r in motifs(B,W)]
def activate():
    # Assignment affects move hints in this Python worker only. Rule and certificate
    # checks use V and the original references imported into the judge.
    N.fives=fives;N.straight_templates=shapes;N.in_area=inside
    N.Worker.starts=lambda self,p:starts(p)
def cases():
    ps=[]
    for h in ROOTS:
        z=read(D/'end-6'/'checkpoint'/'width-v21'/(h+'-progress.json'))
        p=[bytes.fromhex(k) for k in z['paths']]
        ps+=sorted(p,key=sha)[:475]
    return list(dict.fromkeys(ps))
def validate():
    import random
    ps=cases();rng=random.Random(4517)
    for i in range(180):
        ps.append(bytes(rng.sample(range(225),rng.randrange(1,18)*2)))
    ps+=[moves('H8 H9 I8 I9 J8 J9'),moves('A1 A2 B1 B2 D1 D2 E1 E2 F1 F2'),moves('L12 A1 M13 A2 N14 A3 O15 B1')]
    ps=[p for p in ps if len(p)%2==0 and p]
    ref=[];changed=0
    N.fives.cache_clear()
    ts=time.perf_counter()
    for p in ps:
        a=p[:-1];real=N.fives(p)[:]
        patterns=N.straight_templates(a)
        moves0=N.Worker.starts(None,p)[:]
        moves1=N.Worker.starts(None,p)[:]
        if moves0!=moves1:changed+=1
        N.fives.cache_clear()
        ref.append((real,patterns,moves0))
    build=time.perf_counter()-ts
    for n in range(226):
        for m in range(226):require(inside(m,bytes([n]))==V.in_area(m,[n]),'area reference')
    for p,(e,t,o) in zip(ps,ref,strict=True):
        require(fives(p)==e and shapes(p[:-1])==t and starts(p)==o,'geometry equivalence')
        x=fives(p);x.append(225)
        require(fives(p)==e and starts(p)==starts(p),'hint pollution')
        require(all(V.in_area(m,p)==inside(m,p) for m in range(226)),'area')
    results={}
    for label in ('prior','fast','fast_reverse','prior_reverse'):
        fast=label.startswith('fast');N.fives.cache_clear();motifs.cache_clear();ends.cache_clear();reach.cache_clear()
        tick=time.perf_counter();res=[]
        for p in (ps[::-1] if label.endswith('reverse') else ps):
            a=p[:-1]
            if fast:result=(fives(a),shapes(a),starts(p),[m for m in range(225) if m not in a and inside(m,a)])
            else:result=(N.fives(a)[:],N.straight_templates(a),N.Worker.starts(None,p)[:],[m for m in range(225) if m not in a and V.in_area(m,a)])
            res.append(result)
        results[label]=time.perf_counter()-tick
        if 'reverse' in label:res.reverse()
        if label=='prior':old=res
        else:require(old==res,'hint result')
    result=dict(boards=len(ps),mutated=changed,area_checks=len(ps)*226+226**2,seconds=results,source=sha(Path(__file__).read_bytes()).hex(),passed=True)
    atomic(A/'shape.json',result);print(result)
if __name__=='__main__':validate()
