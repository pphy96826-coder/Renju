"""Batch a single movable White stone through the entire branching Black strategy.

The common board B,W omits the movable stone e. Each bit e of P denotes a
different real board B,W+e. Only return e if the same action template works
on every path of the actual game (and the extra virtual White pass).
"""
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from .verify import TAG,N,PASS,need,nat,digest,check_input,validate,verify
from collections import Counter
from functools import lru_cache

def _ref():
    file=Path(__file__).resolve().parents[2]/'math_proof'/'reference.py'
    spec=spec_from_file_location('v75judge',file)
    mod=module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

ref=_ref()
ALL=ref.ALL
def near(x,y):
    a,b=abs(x%15-y%15),abs(x//15-y//15)
    return max(a,b)<=3 or (max(a,b)==4 and min(a,b) in (0,4))
ZONE=[sum(1<<j for j in range(N) if near(i,j)) for i in range(N)]

def prefix(p):
    B=W=area=0
    for i,x in enumerate(p):
        bit=1<<x
        if i%2:
            W|=bit
            need(not any((W&s)==s for s,_ in ref.FIVE_AT[x]),'White has already won')
        else:
            need((i==0 or area&bit) and ref.judge(B,W,x)[0]==ref.OK,'bad Black prefix')
            B|=bit
        area|=ZONE[x]
    return B,W

def from_v74(rows,strategies,row_id,q):
    """Expand a full short leaf (type 3) from the exported v74 graph."""
    need(nat(row_id,len(rows)) and rows[row_id][0]==3,'a type-3 proof leaf is required')
    _,b,d,_,source,idx=rows[row_id]
    old=bytes.fromhex(source)
    need(type(q) is bytes and len(q)%2==0 and q[:2]==old[:2] and len(q)==len(old)
         and all(sorted(q[i::2])==sorted(old[i::2]) for i in (0,1)),'source board')
    need(nat(idx,len(strategies)) and strategies[idx][:2]==[b,d],'source action')
    def read(j,occupied,left):
        need(nat(j,len(strategies)) and left>0,'strategy child')
        b,d,f,*a=strategies[j]
        need(nat(b) and b not in occupied and 1<=d<=left,'source branch')
        occ=occupied|{b}
        kids={};wins=[]
        if f==-3:
            table=dict(zip(a[1::2],a[2::2]))
            need(len(a)==1+2*len(table),'source overrides')
            for w in range(N+1):
                if w not in occ:
                    kids[str(w)]=read(table.get(w,a[0]),occ if w==PASS else occ|{w},d-2)
        elif f>=0:
            need(len(a)==1 and f not in occ,'source force')
            wins=[f]
            kids[str(f)]=read(a[0],occ|{f},d-2)
        elif f==-1:wins=a
        else:need(f==-2 and not a,'source terminal')
        return dict(b=b,d=d,f=f,w=kids,wins=wins)
    return read(idx,set(q),d)

def compile_proof(proof):
    """Compile v73 nodes to a compact strategy DAG with explicit pass fallback."""
    rows=[];cache={}
    def pack(v,left):
        need(type(v) is dict and {'b','d','f','w','wins'}<=v.keys(),'incomplete proof')
        b,d,f,kids,wins=[v[x] for x in ('b','d','f','w','wins')]
        need(nat(b) and type(d) is int and 1<=d<=left and type(f) is int and -3<=f<N,'node')
        need(type(kids) is dict and type(wins) is list and all(nat(w) for w in wins),'node fields')
        row=[b,d,f]
        if f==-3:
            # Reject width-limited policies. Original occupied cells may be
            # newly legal. Replay the virtual pass child for those too.
            need('225' in kids and not wins and 191<=len(kids)<=225 and all(type(w) is str and
                 w.isdecimal() and str(int(w))==w and int(w)<=N and int(w)!=b for w in kids),'all-response map')
            fallback=pack(kids['225'],d-2)
            row.append(fallback)
            for w in sorted(map(int,kids)):
                if w==PASS:continue
                j=pack(kids[str(w)],d-2)
                if j!=fallback:row.extend((w,j))
        elif f>=0:
            need(set(kids)=={str(f)} and wins==[f],'forced map')
            row.append(pack(kids[str(f)],d-2))
        elif f==-1:
            need(not kids,'fork map')
            row.extend(sorted(wins))
        else:need(not kids and not wins,'terminal map')
        key=tuple(row)
        if key not in cache:
            cache[key]=len(rows);rows.append(row)
        return cache[key]
    pack(proof,19)
    validate(rows)
    return rows

_windows=[0]*N
for k,(segment,_) in enumerate(ref.LINES):
    for v in ref.bits(segment):_windows[v]|=1<<k
@lru_cache(maxsize=16384)
def threats(W):
    if not W:return 0,0,0
    last=W&-W
    one,two,three=threats(W^last)
    affected=_windows[last.bit_length()-1]
    return one|affected,two|(one&affected),three|(two&affected)
def counter(B,W):
    """Real additions e that let White win on its next turn."""
    bad=0
    for k in ref.bits(threats(W)[2]):
        line=ref.LINES[k][0]
        if B&line:continue
        missing=line&~W
        n=missing.bit_count()
        if n<=1:return ALL
        if n==2:bad|=missing
    return bad

def v74_template(strategies,strategy_id):
    """Copy one v74 full strategy in child-first order without expanding its defaults."""
    rows=[];cache={}
    def emit(j,left):
        need(nat(j,len(strategies)) and left>=1,'strategy child')
        if j in cache:return cache[j]
        b,d,f,*a=strategies[j]
        need(nat(b) and type(d) is int and 1<=d<=left and type(f) is int and -3<=f<N,'strategy depth')
        row=[b,d,f]
        if f==-3:
            need(len(a)%2==1 and all(nat(w) for w in a[1::2]),'default must include pass')
            row.append(emit(a[0],d-2))
            for w,v in sorted(zip(a[1::2],a[2::2])):
                row.extend((w,emit(v,d-2)))
        elif f>=0:
            need(len(a)==1,'forced child')
            row.append(emit(a[0],d-2))
        elif f==-1:row.extend(sorted(a))
        else:need(not a,'finish')
        cache[j]=len(rows);rows.append(row)
        return cache[j]
    emit(strategy_id,19)
    validate(rows)
    return rows

def reduce_v74(p,rows,strategies,row_id,limit=19,candidates=None):
    need(nat(row_id,len(rows)) and rows[row_id][0]==3,'expected short leaf')
    _,b,d,_,_,sid=rows[row_id]
    template=v74_template(strategies,sid)
    need(template[-1][:2]==[b,d],'source short action')
    return reduce_rows(p,template,limit,candidates)
def reduce(p,proof,limit=19,candidates=None):
    return reduce_rows(p,compile_proof(proof),limit,candidates)
def reduce_rows(p,rows,limit=19,candidates=None):
    validate(rows)
    check_input(p,limit)
    B,W=prefix(p)
    free=ALL&~(B|W)
    if candidates is None:group=free
    else:
        v=list(candidates)
        need(all(nat(x) and free&(1<<x) for x in v) and len(v)==len(set(v)),'real empty candidates')
        group=sum(1<<x for x in v)
    steps=[]
    for b,d,f,*rest in rows:
        steps.append((b,d,f,rest,dict(zip(rest[1::2],rest[2::2])) if f==-3 else {}))
    stats=Counter()
    def walk(B,W,E,j):
        if not E:return 0
        b,d,f,a,override=steps[j]
        stats['nodes']+=1
        stats['represented']+=E.bit_count()
        taken=B|W
        bbit=1<<b
        if taken&bbit:return 0
        E&=~bbit
        if not taken&ZONE[b]:E&=ZONE[b]
        if not E:return 0
        status,dep=ref.judge(B,W,b)
        expected=ref.FIVE if f==-2 else ref.OK
        good=E&~dep if status==expected else 0
        for e in ref.bits(E&dep):
            stats['dependency_rechecks']+=1
            if ref.judge(B,W|(1<<e),b)[0]==expected:good|=1<<e
        if not good or f==-2:return good
        B|=bbit
        good&=~counter(B,W)
        if not good:return 0
        if f==-1:
            ends=[x for x in a if not ((B|W)>>x&1) and ref.judge(B,W,x)[0]==ref.FIVE]
            if len(ends)<2:return 0
            if len(ends)==2:good&=~((1<<ends[0])|(1<<ends[1]))
            return good
        if f>=0:
            m=1<<f
            if (B|W)&m or ref.judge(B,W,f)[0]!=ref.FIVE:return 0
            return walk(B,W|m,good&~m,a[0])
        stats['full']+=1
        good=walk(B,W,good,a[0])
        # Try exceptions first. w=e is unavailable on exactly one board.
        free=ALL&~(B|W)
        for w in override:
            if not good:return 0
            bit=1<<w
            if free&bit:
                good=(good&bit)|walk(B,W|bit,good&~bit,override[w])
                free^=bit
        for w in ref.bits(free):
            if not good:return 0
            bit=1<<w
            good=(good&bit)|walk(B,W|bit,good&~bit,a[0])
        return good
    b,d=rows[-1][:2]
    possible=group&~ref.completions(W,B,False)
    ok=walk(B,W,possible,len(rows)-1) if d<=min(limit,34-len(p)) else 0
    covered=list(ref.bits(ok))
    token=None
    if covered:
        token=dict(kind=TAG,p=p.hex(),rows=rows,covered=covered)
        token['digest']=digest(token)
    return dict(covered=covered,unknown=list(ref.bits(group&~ok)),token=token,
                depths={w:d for w in covered},b=b,d=d,stats=dict(stats))
