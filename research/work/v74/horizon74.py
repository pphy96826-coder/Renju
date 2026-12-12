"""Short ranked negatives only. Unknown, missing ranks and positive candidates never retire an action.
Input p is a verified live 30 or 32-stone prefix with Black to move, and lookup(a) reads only
the first eight frozen replies to the actual Black move at a[-1]. No ranking is synthesized.
"""
from functools import lru_cache
import ctypes as C

def squares(m):
    while m:
        x=m&-m;yield x.bit_length()-1;m-=x
def runs():
    for b in range(225):
        for u,v in ((1,0),(0,1),(1,1),(1,-1)):
            def bit(i):
                x,y=b%15+i*u,b//15+i*v
                return 1<<(x+15*y) if 0<=x<15 and 0<=y<15 else 0
            if bit(4):yield sum(bit(i) for i in range(5)),bit(-1)|bit(5)
LINES=tuple(runs())
ALL=(1<<225)-1
def near(x,y):
    a,b=abs(x%15-y%15),abs(x//15-y//15)
    return max(a,b)<=3 or max(a,b)==4 and min(a,b) in (0,4)
ZONE=[sum(1<<j for j in range(225) if near(i,j)) for i in range(225)]
def shape(q):return sum(1<<i for i in q[::2]),sum(1<<i for i in q[1::2])
@lru_cache(16384)
def pos(B,W):
    wins=threats=0;pairs={};start=0
    for s,rim in LINES:
        if not s&B:
            gap=s&~W
            if gap and not gap&(gap-1):threats|=gap
        if s&W or B&rim:continue
        gap=s&~B;n=gap.bit_count()
        if n==1:wins|=gap
        elif n==2:
            a=gap&-gap;b=gap^a
            x=a.bit_length()-1;y=b.bit_length()-1
            pairs[x]=pairs.get(x,0)|b
            pairs[y]=pairs.get(y,0)|a
            start=ALL
        elif n==3:start|=gap
    return wins,threats,pairs,start
def area(p):
    mask=0
    for x in p:mask|=ZONE[x]
    return mask
def valid(a,ws):
    if not ws or len(ws)!=8 or len(set(ws))!=8:return False
    scope=area(a)
    return all(type(w)==int and 0<=w<225 and w not in a and scope&(1<<w) for w in ws)
def c_foul(lib):
    # Safe only after checking that the move is not an immediate exact five.
    P=C.c_uint8*225
    lib.point_foul.argtypes=[C.POINTER(C.c_uint8),C.c_int];lib.point_foul.restype=C.c_int
    @lru_cache(512)
    def board(p):
        a=P()
        for i,x in enumerate(p):a[x]=1+i%2
        return a
    def foul(p,b):return bool(lib.point_foul(board(p),b))
    return foul

class Bound:
    def __init__(self,lookup,foul=None,*,must_block=False):
        # must_block requires the legacy project action filter: any legal nonterminal
        # Black action must disarm ALL immediate White wins before consulting the ranks.
        self.lookup=lookup;self.foul=foul;self.must_block=must_block
    def _rank(self,p,b):
        a=p+bytes((b,));ws=self.lookup(a)
        return tuple(ws) if valid(a,ws) else None
    def last3(self,p):
        if len(p)!=32:raise ValueError('expected 32-stone prefix')
        B,W=shape(p);wins,threats,pairs,_=pos(B,W)
        if wins:return dict(state='candidate',immediate=list(squares(wins)))
        checks=[];missing=[];legal=[]
        for b,ends in pairs.items():
            if self.must_block and threats&~(1<<b):continue
            if self.foul and self.foul(p,b):continue
            legal.append(b)
            # Two endpoints are a candidate; a winning White reply could still refute.
            if ends.bit_count()>1 and not threats&~(1<<b):
                return dict(state='candidate',b=b,ends=list(squares(ends)))
            ws=self._rank(p,b)
            if not ws:missing.append(b);continue
            w=next((w for w in ws if threats&(1<<w) or not ends&~(1<<w)),None)
            if w is None:return dict(state='candidate',b=b,ends=list(squares(ends)))
            checks.append([b,w])
        return dict(state='unknown' if missing else 'cut',legal=legal,blocks=checks,missing=missing)
    def black31(self,p,b,ws=None):
        if len(p)!=30 or not 0<=b<225 or b in p:raise ValueError('expected 30-stone prefix and empty b')
        B,W=shape(p);wins,threats,pairs,start=pos(B,W);t=1<<b
        if wins&t:return dict(state='candidate',b=b)
        if self.must_block and threats&~t:return dict(state='cut',b=b,reason='mandatory')
        if self.foul and self.foul(p,b):return dict(state='cut',b=b,reason='forbidden')
        if not wins and not start&t:return dict(state='cut',b=b,reason='no_three_stone_path')
        a=p+bytes((b,))
        if ws is None:ws=self._rank(p,b)
        if not valid(a,ws):return dict(state='unknown',b=b,ask=a.hex())
        after=pos(B|t,W)[0]
        missed=[]
        for w in ws:
            z=1<<w
            if z&threats:return dict(state='cut',b=b,w=w,reason='white_five')
            if after&~z:continue
            q=a+bytes((w,))
            result=self.last3(q)
            if result['state']=='cut':return dict(state='cut',b=b,w=w,reason='child',child=result)
            if result['state']=='unknown':missed.extend((q+bytes((c,))).hex() for c in result['missing'])
        return dict(state='unknown' if missed else 'candidate',b=b,asks=missed)
    def last5(self,p):
        if len(p)!=30:raise ValueError('expected 30-stone prefix')
        B,W=shape(p);wins,threats,pairs,start=pos(B,W)
        if wins:return dict(state='candidate',immediate=list(squares(wins)))
        options=start&area(p)&~(B|W)
        if self.must_block and threats:options&=threats if threats.bit_count()==1 else 0
        blockers=[]
        for b in squares(options):
            result=self.black31(p,b)
            if result['state']!='cut':return result
            blockers.append(result)
        return dict(state='cut',checks=blockers)
    def dead(self,p):
        return (len(p)==32 and self.last3(p)['state']=='cut' or
                len(p)==30 and self.last5(p)['state']=='cut')
