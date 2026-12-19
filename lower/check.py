"""Independent checker for a White survival strategy. Python 3.10+.
No search engine, generation zone, Black move locks or evaluation.
The input is a pre-order stream of single-byte moves. Replay uses
independent bit-set transitions for all 572 five-cell intervals.
"""
from pathlib import Path
import time,hashlib,sys,gzip
from functools import lru_cache
from reference import ALL,OK,FIVE,LONG,bits,judge,completions,FIVE_AT,LINES
N=225
def need(ok,m):
    if not ok:raise ValueError(m)
def cell(x):return chr(65+x%15)+str(15-x//15)
def xy(s):return (15-int(s[1:]))*15+ord(s[0])-65
# An interval is active for a colour if the other colour has no stone in it.
# XORs are not used. The maps are bitsets indexed by intervals.
interval=[];inc=[0]*N
for x in range(N):
    for dx,dy in ((1,0),(0,1),(1,1),(-1,1)):
        def at(i):
            a,b=x%15+dx*i,x//15+dy*i
            return 1<<(a+15*b) if 0<=a<15 and 0<=b<15 else 0
        if not at(4):continue
        s=sum(at(j)for j in range(5))
        for p in bits(s):inc[p]|=1<<len(interval)
        interval.append((s,at(-1)|at(5),at(0),at(5),at(-1)|at(6)))
need(set((s,e)for s,e,*_ in interval)==set(LINES) and len(interval)==572,'wrong lines')
init=((1<<572)-1,0,0,0,0)
@lru_cache(maxsize=65536)
def cover(m):
    if not m:return 0
    if m.bit_count()>128:
        covered=0
        for j in bits(m):covered|=interval[j][0]
        return covered
    z=m&-m
    return interval[z.bit_length()-1][0]|cover(m^z)
def put(P,m):
    a,b,c,d,e=P
    return (a&~m,(b&~m)|(a&m),(c&~m)|(b&m),(d&~m)|(c&m),(e&~m)|(d&m))
def remove(P,m):
    n=~m
    return (P[0]&n,P[1]&n,P[2]&n,P[3]&n,P[4]&n)
def open4(threes,B,W):
    for i in bits(threes):
        s,_,l,r,e=interval[i]
        if r and not ((l|r)&(B|W)) and not (e&B):
            return True
    return False
def protected(threes,B):
    s=0
    for i in bits(threes):
        mask,e,*_=interval[i]
        if not e&B:s|=mask
    return s
def available2(twos,B,W,tight=False):
    m=0
    for i in bits(twos):
        s,_,l,r,e=interval[i]
        if r and not ((l|r)&(B|W)) and not (e&B):
            m|=(s^l if tight else s)
    return m
def three_safe(P,B,W,requirements=False):
    # No open three initially. A new threat must use the trial stone.
    # For each first Black move, exhibit a single White reply covering
    # all immediate Black wins and all geometrical straight-four attacks.
    if open4(P[3],B,W):return False
    stops={}
    for i in bits(P[3]):
        s,outer,*_=interval[i]
        if outer&B:continue
        empty=s&~B
        for b in bits(empty):stops[b]=stops.get(b,ALL)&(empty^(1<<b))
    for i in bits(P[2]):
        s,_,l,r,e=interval[i]
        if not r or (l|r)&(B|W) or e&B:continue
        within=(s^l)&~B
        for b in bits(within):
            stops[b]=stops.get(b,ALL)&((within^(1<<b))|l|r)
    if requirements and all(stops.values()):return stops
    return all(stops.values())
def one_extra(P,B,W):
    """Set of individual Black additions that still require explicit play."""
    base=three_safe(P,B,W,True)
    need(isinstance(base,dict),'unjustified quiet position')
    blocked=0
    extra={}
    for n in (1,2):
        for i in bits(P[n]):
            s,edge,l,t,e=interval[i]
            room=t and not (l|t)&(B|W) and not e&B
            if n==1 and not room:continue
            if n==2 and edge&B:continue
            gaps=s&~B
            if n==2 and room:blocked|=gaps&~l
            if n==1:gaps&=~l
            for u in bits(gaps):
                for b in bits(gaps^(1<<u)):
                    left=gaps^(1<<u)^(1<<b)
                    if n==1:left|=l|t
                    p=(u,b)
                    extra[p]=extra.get(p,base.get(b,ALL))&left
                    if not extra[p]:blocked|=1<<u
    return blocked
def defenses(P,Q,B,W,r,g):
    """Move sets are recomputed here. No search-engine hint is trusted."""
    exits={}
    for i in bits(Q[3]):
        holes=interval[i][0]&~W
        for p in bits(holes):
            exits[p]=exits.get(p,0)|(holes^(1<<p))
    necessary=ALL
    for w,m in exits.items():
        if m.bit_count()<2:continue
        necessary&=(1<<w)|(m if m.bit_count()==2 else 0)
        if r:g[0]|=m|(1<<w)
    need(necessary!=ALL,'no White double threat')
    if r:
        g[0]|=protected(P[2],B)
        if r>=2:g[1]|=P[1]
        if r>=3:g[2]|=P[0]
    return (necessary|protected(P[3],B))&~(W|B)
def last_pair(P,B,W,r,g,point):
    for n in range(3,max(-1,2-r),-1):
        for i in bits(P[n]&inc[point]):
            s,_,l,t,e=interval[i]
            if not t or l==1<<point or (l|t)&(B|W) or e&B:continue
            need(n<3,'Black can build a straight four on the forced reply')
            if n==2:g[0]|=s
            else:g[2-n]|=1<<i
def symmetry(p,t):
    x,y=p%15,p//15
    if t&4:x,y=y,x
    return (14-x if t&1 else x)+15*(14-y if t&2 else y)
def transform(B,W,t):
    need(0<=t<8,'not a board isometry')
    b=w=0;p=q=init
    for j in bits(B):
        d=symmetry(j,t)
        b|=1<<d;p=put(p,inc[d]);q=remove(q,inc[d])
    for j in bits(W):
        d=symmetry(j,t)
        w|=1<<d;q=put(q,inc[d]);p=remove(p,inc[d])
    return b,w,p,q
def zero():return [0,0,0,0]
# Guard semantics for any set X of <=rank additional Black stones.
# No X touches component 0. In each interval of component i at most i
# members of X are allowed. No constraint is needed at i >= rank.
class Verify:
    def __init__(self,data):
        self.data=data
        self.cursor=self.nodes=self.exception=self.group=self.force=self.foul=0
        self.layers={};self.top=None
        self.cuts=self.rotations=self.pairs=0
    def response(self,B,W,P,Q,k,rank,regular=False):
        nxt=self.data[self.cursor];self.cursor+=1
        if nxt==255 and regular:return None
        need(nxt<N and ((B|W)>>nxt)&1==0,'White uses occupied or invalid point')
        m=inc[nxt];w=1<<nxt
        need(not Q[4]&m,'White win belongs in the immediate rule')
        r=self.check(B,W|w,remove(P,m),put(Q,m),k-1,rank)
        r[0]|=w
        return r
    def check(self,B,W,P,Q,k,rank):
        self.nodes+=1
        if k==self.k:self.top={}
        stat=self.layers.setdefault(k,[0,0,0,0]);stat[0]+=1
        free=ALL&~(B|W)
        for i in bits(P[4]):
            need(B&interval[i][1],'unanswered immediate Black win')
        hold=zero()
        if rank:
            hold[0]=protected(P[3],B)
            for j in range(1,min(rank,4)):hold[j]=P[3-j]
        if k==1:
            hold[0]&=free
            return hold
        # A White completion persists unless Black occupies the hole.
        threats=cover(Q[4])&free
        if self.modern and not rank and k>=4 and threats.bit_count()<2 and self.data[self.cursor]==250:
            t=self.data[self.cursor+1];self.cursor+=2
            need(self.data[self.cursor]!=250,'chained orientation with no move')
            self.nodes-=1;stat[0]-=1;self.rotations+=1
            self.check(*transform(B,W,t),k,0)
            if k==self.k:self.top={'orientation':t}
            return zero()
        if threats:
            hold[0]|=threats
            if threats&(threats-1):
                self.force+=free.bit_count();stat[3]+=free.bit_count()
                hold[0]&=free
                return hold
            special=threats
            self.force+=free.bit_count()-1;stat[3]+=free.bit_count()-1
            if self.modern and k==2 and self.data[self.cursor]==251:
                last_pair(P,B,W,rank,hold,threats.bit_length()-1)
                self.cursor+=1;self.pairs+=1
                hold[0]&=free
                return hold
        elif k==2 and not open4(P[3],B,W):
            # Without an immediate five or an open four after the next
            # legal Black move, White can always cover the only winning hole.
            if rank:
                tight=self.modern and self.cursor<len(self.data) and self.data[self.cursor]==249
                if tight:self.cursor+=1
                hold[0]|=available2(P[2],B,W,tight) if self.version else cover(P[2])
                if rank>1:
                    if not tight:hold[1]|=P[1]
                    else:
                        for i in bits(P[1]):
                            _,_,l,r,e=interval[i]
                            if r and not (l|r)&(B|W) and not e&B:hold[1]|=1<<i
                if rank>2:hold[2]|=P[0]
            hold[0]&=free
            return hold
        elif self.version and k==3 and rank==0 and self.data[self.cursor]==253:
            self.cursor+=1
            need(three_safe(P,B,W),'false assertion for last three Black moves')
            return hold
        elif self.modern and rank==1 and k==3 and self.data[self.cursor]==248:
            self.cursor+=1
            hold[0]=(hold[0]|one_extra(P,B,W))&free
            return hold
        elif self.modern and 3<=k<=5 and self.data[self.cursor]==252:
            self.cursor+=1;self.cuts+=1
            special=defenses(P,Q,B,W,rank,hold)
            n=free.bit_count()-special.bit_count()
            self.group+=n;stat[2]+=n
        else:
            # Black's actual stone is supplied by the lift, never by a
            # real pass. The subproof permits one extra arbitrary stone.
            if k==self.k and self.data[self.cursor]<N:self.top['default_move']=cell(self.data[self.cursor])
            r=self.response(B,W,P,Q,k,rank+1,True)
            if r is None:special=free
            else:
                special=free&r[0]
                n=free.bit_count()-special.bit_count()
                self.group+=n;stat[2]+=n
                if rank:
                    hold[0]|=r[0]|cover(r[1])
                    if rank>1:hold[1]|=r[2]
                    if rank>2:hold[2]|=r[3]
                if k==self.k:self.top['default']=n
        # Every point not justified by the general proof or a White win
        # must now have its own move or be a genuine Black foul.
        for b in bits(special):
            self.exception+=1;stat[1]+=1
            t=self.data[self.cursor]
            if k==self.k:self.top[cell(b)]=cell(t) if t<N else 'foul'
            if t==254:
                need(judge(B,W,b)[0]>=LONG,'legal move mislabelled as a foul')
                self.cursor+=1;self.foul+=1
                if rank:hold[0]=free
            else:
                # Covering an extra (even illegal) Black move is safe.
                m=inc[b]
                r=self.response(B|1<<b,W,put(P,m),remove(Q,m),k,rank)
                for j in range(min(rank,4)):hold[j]|=r[j]
        hold[0]&=free
        return hold
    def run(self):
        header,self.data=self.data.split(b'\n',1)
        tag,rest=header.split(b' ',1)
        need(tag in (b'H35a',b'H35b',b'H35c',b'H35w'),'unknown format')
        self.version=tag!=b'H35a'
        self.modern=tag==b'H35c'
        end,n,*q=map(int,rest.split())
        need(2<=n==len(q)<end<=35 and not n%2 and end%2 and q[0]==112,'invalid initial data')
        B=W=0;P=Q=init
        for j,p in enumerate(q):
            need(0<=p<N and not (B|W)&(1<<p),'invalid prefix')
            m=inc[p]
            if j%2:
                W|=1<<p;Q=put(Q,m);P=remove(P,m)
                wins=any(W&s==s for s,e in FIVE_AT[p])
                need(wins==(tag==b'H35w' and j==n-1),'unexpected White terminal state')
            else:
                need(judge(B,W,p)[0]==OK,'Black foul or win in prefix')
                B|=1<<p;P=put(P,m);Q=remove(Q,m)
        self.k=(end-n+1)//2
        if tag!=b'H35w':self.check(B,W,P,Q,self.k,0)
        need(self.cursor==len(self.data),'unexpected extra data')
        return (' '.join(map(cell,q)),end)
def unpack(path):
    raw=Path(path).read_bytes()
    return gzip.decompress(raw)if raw[:2]==b'\x1f\x8b'else raw
if __name__=='__main__':
    if len(sys.argv)<2:raise SystemExit("usage: python3 check.py certificate.bin[.gz] ...")
    for p in sys.argv[1:]:
        t=time.monotonic()
        v=Verify(unpack(p));history,end=v.run()
        print('PASS through B',end,'from',history,'nodes',v.nodes,'explicit',v.exception,
              'grouped',v.group,'white win',v.force,'fouls',v.foul,'wall',round(time.monotonic()-t,3),flush=True)
        print('k: nodes, explicit, grouped, white win',v.layers,flush=True)
