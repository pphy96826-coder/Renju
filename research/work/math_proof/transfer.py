"""Check batch transfer independently with sets. No C library or solver."""
import hashlib,json,base64
from functools import lru_cache
from pathlib import Path
from collections import Counter
from reference import ALL,LINES,FIVE_AT,judge,OK,FIVE,completions
def check(flag,msg):
    if not flag:raise ValueError(msg)
def near(x,y):
    dx,dy=abs(x%15-y%15),abs(x//15-y//15)
    return max(dx,dy)<=3 or (max(dx,dy)==4 and min(dx,dy) in (0,4))
ZONE=[sum(1<<j for j in range(225) if near(i,j)) for i in range(225)]
@lru_cache(maxsize=None)
def prefix(p):
    if not p:return 0,0,0
    B,W,area=prefix(p[:-1]);t=p[-1];v=1<<t
    check(t<225 and not (B|W)&v,'occupied')
    if len(p)&1:
        check((area&v if area else t==112) and judge(B,W,t)[0]==OK,'invalid Black prefix')
        B|=v
    else:
        W|=v
        check(all(W&seg!=seg for seg,_ in FIVE_AT[t]),'terminal White prefix')
    return B,W,area|ZONE[t]
def line(B,W,attacks,d):
    bad=completions(W,B,False);foul=0
    for i,b in enumerate(attacks):
        q=1<<b
        check((B|W)&ZONE[b],'attack outside')
        status,dependency=judge(B,W,b);foul|=dependency&~q;bad|=q
        check(status<=FIVE,'prohibited')
        if status==FIVE:
            check(2*i+1==d,'distance')
            return bad,foul
        B|=q
        endpoints=completions(B,W)
        check(endpoints,'no threat');bad|=endpoints
        for seg,_ in LINES:
            if B&seg:continue
            missing=seg&~W
            check(missing&(missing-1),'White wins')
            if missing.bit_count()==2:bad|=missing
        if endpoints&(endpoints-1):
            check(2*i+3==d,'fork distance')
            return bad,foul
        W|=endpoints
    raise ValueError('unfinished attack')
def scan():
    raw=Path(__file__).with_name('coverage.json').read_bytes()
    check(hashlib.sha256(raw).hexdigest()=='1e1a2c16e59682961cf336dd4a854363bc2402fd8d1163f61f9487e51ce9d068','coverage')
    counts=Counter();residual=[]
    for i,r in json.loads(raw)['rows'].items():
        p=bytes.fromhex(r['p']);B,W,A=prefix(p);free=ALL&~(B|W)
        a=base64.b64decode(r['which']);d=base64.b64decode(r['depth'])[225]
        if not d:continue
        check(len(p)+d+1<=35,'budget')
        bad,foul=line(B,W,r['pool'][a[225]],d)
        possible=free&~(bad|foul)
        outside=free&~A;remaining=outside&~possible
        check(remaining==sum(1<<x for x in range(225) if (1<<x)&outside and a[x]==255),
              'outside coverage disagrees with C scan')
        if remaining:residual.append((int(i),d,remaining.bit_count(),(remaining&bad).bit_count(),(remaining&foul).bit_count()))
        counts.update(dict(nodes=1,outside=outside.bit_count(),outer_passed=(possible&~A).bit_count(),
             inside=(free&A).bit_count(),inner_passed=(possible&A).bit_count(),short=int(d<=7),
             outer_short_passed=(possible&~A).bit_count() if d<=7 else 0,
             outer_long_passed=(possible&~A).bit_count() if d>7 else 0,
             full_outer_nodes=int(not remaining),foul_nodes=int(bool(foul)),foul_hits=(foul&free).bit_count()))
    print(dict(sorted(counts.items())))
    print('left outside',sum(z[2] for z in residual),len(residual),sorted(residual)[:16])
if __name__=='__main__':scan()
