from helper import *
from reference import completions,LINES
from cost.api import rank
from functools import lru_cache

def threats(q):
    B=mask(q[::2]);W=mask(q[1::2]);th={}
    for l,_ in LINES:
        if l&B or (l&W).bit_count()!=3:continue
        blanks=l&~W
        for w in bits(blanks):th[w]=th.get(w,0)|blanks
    return [z for z in th.values()if z.bit_count()>=3]
def options(q):
    B,W=mask(q[::2]),mask(q[1::2])
    must=threats(q)
    options={};weights=Counter()
    for l,_ in LINES:
        if l&W:continue
        n=(l&B).bit_count()
        if n>=1:
            for b in bits(l&~B):weights[b]+=10**(n-1)
    for b in sorted(bits(area(q)),key=lambda v:-weights[v]):
        if must and not all(t&(1<<b)for t in must)and not completions(B|(1<<b),W):continue
        if rank(q,[dict(b=b,covered={})],locked=PINS.get(colored(q),-1)):options[b]=weights[b]
    return options
if __name__=='__main__':
    for j,(p,m) in frontier().items():
        if m.bit_count()<50 and len(p)>=8:continue
        r=options(p[:-1])
        print(j,seq(p),m.bit_count(),len(r),seq(list(r)[:10]))
