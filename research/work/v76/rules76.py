from base76 import *
from reference import completions,judge,FIVE,OK,FIVE_AT
from functools import lru_cache
from kill.api import _digest,FORMAT
BASE=pos('H8 E11 I7')
REF=bytes([x%15*15+x//15 for x in range(225)]+list(range(225,256)))
def flip(p):return p.translate(REF)
def key(p):
    return min(colored(p),colored(flip(p)))
def record(q,nodes):
    t={'format':FORMAT,'p':q.hex(),'b':nodes[-1][0],'d':nodes[-1][1],'nodes':nodes}
    t['sha256']=_digest(t)
    return t
def frontier():
    prior=read(V/'results/frontier.json.gz')['nodes']
    out={}
    for j,(h,m,d) in prior.items():
        p=bytes.fromhex(h)
        if p[1]!=64:continue
        out[colored(p)]=int(m,16)
    need(len(out)==1529,'missing baseline')
    return out
PRIOR=frontier()
@lru_cache(None)
def required(a):
    """Return physical reply mask. None means illegal, foul or immediate white win."""
    q,b=a[:-1],a[-1]
    B=mask(q[::2]);W=mask(q[1::2])
    if b in q or len(a)>35 or not (area(q)>>b)&1:return None
    status=judge(B,W,b)[0]
    if status==FIVE:return 0
    if status!=OK or len(a)>33:return None
    B|=1<<b
    if completions(W,B,False):return None
    f=completions(B,W)
    m=ALL&~(B|W)
    if f:m=f if f.bit_count()==1 else 0
    m&=PRIOR.get(colored(a),ALL)
    return m
def valid(q):
    need(q.startswith(BASE) and len(q)%2==0 and len(q)<=34 and max(q)<225 and len(set(q))==len(q),'illegal prefix')
    B=W=0
    for i,b in enumerate(q):
        if i%2==0:
            need((i==0 or area(q[:i])>>b&1) and judge(B,W,b)[0]==OK,'bad black')
            B|=1<<b
        else:
            W|=1<<b
            need(not any(W&z==z for z,_ in FIVE_AT[b]),'premature White win')
