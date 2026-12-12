"""Local augmentation of v40. The original v21 verifier remains the certificate boundary."""
from collections import Counter,defaultdict
from functools import lru_cache
import time,json,os,hashlib
from pathlib import Path

# Every possible exact five. For an incomplete window with two empty squares,
# either choice for B33 leaves the other square as the only B35 on that line.
def windows():
    for x in range(15):
        for y in range(15):
            for dx,dy in ((1,0),(0,1),(1,1),(1,-1)):
                def point(i):
                    u,v=x+i*dx,y+i*dy
                    return (1<<(u+15*v)) if 0<=u<15 and 0<=v<15 else 0
                if point(4):
                    yield sum(point(i) for i in range(5)),point(-1)|point(5)
FIVE=tuple(windows())
def squares(mask):
    while mask:
        bit=mask&-mask;yield bit.bit_length()-1;mask^=bit
@lru_cache(maxsize=24000)
def geometry(p):
    black=sum(1<<m for m in p[::2]);white=sum(1<<m for m in p[1::2])
    now=set();after=defaultdict(set)
    for line,ends in FIVE:
        if white&line or black&ends:continue
        empty=line&~black
        n=empty.bit_count()
        if n==1:now.add(empty.bit_length()-1)
        elif n==2:
            a,b=squares(empty)
            after[a].add(b);after[b].add(a)
    return tuple(sorted(now)),{k:tuple(sorted(v)) for k,v in after.items()}

def adapt(V,Base,export=False,library=None):
    class Advanced(Base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.extra=Counter()
            self.endmemo={}
            self.exports={}
            self.pool=library.get(self.tag,{}) if library else {}
            self.export_at=time.monotonic()
            self.enabled=self.width==4 and self.max_ply==35
        def last_three(self,p):
            k=V.board(p)
            if k in self.endmemo:
                self.extra['end_cached']+=1
                return self.endmemo[k]
            self.extra['end_tested']+=1
            fixed=self.h.get(k)
            now,pairs=geometry(p)
            # If B33 is pinned and another immediate win exists, other B33
            # moves could leave that pre-existing threat. Defer to v21.
            if now and fixed and fixed[0] not in now:return NotImplemented
            def ok(m):return (not fixed or fixed[0]==m) and V.in_area(m,p)
            immediate=[m for m in now if ok(m)]
            if immediate:
                for m in immediate:
                    if V.check_action(self.r,p,m)==[]:
                        self.extra['end_five']+=1
                        return ('t',m)
                return NotImplemented
            if now:return NotImplemented
            if len(p)==34:
                self.endmemo[k]=None
                self.extra['no_finish']+=1
                return None
            forks=[(b,) for b,ends in pairs.items() if len(ends)>1 and ok(b)]
            if forks:
                t=self._check(p,forks)
                if t:
                    self.extra['end_fork']+=1
                    return t
            # A pre-existing frozen order can omit a sole blocker. Such a
            # width-only win needs a real four-child proof, never a VCF label.
            for b,ends in pairs.items():
                if not ok(b):continue
                a=p+bytes([b]);old=self.frozen.get(V.board(a).hex(),[])[:4]
                if len(ends)==1:
                    if ends[0] in old:continue
                    if len(old)<4 and V.in_area(ends[0],a):
                        # No existing prefix omits the block at width four.
                        # If B33 is legal, check_action rejects immediate White wins.
                        # With one exact-five square, sole_block_order then puts that
                        # square in the first 4. Avoid generating unused orders.
                        # This negative hint is never serialized as proof.
                        self.extra['no_rank_needed']+=1
                        continue
                if time.monotonic()>self.dead:return NotImplemented
                rs=V.check_action(self.r,p,b)
                if rs is None:continue
                if not rs:return ('t',b)
                legal=[w for w in rs if V.in_area(w,a)]
                if not legal:continue
                order=self.get_rank(a,legal)
                if not order:return NotImplemented
                if len(ends)==1 and ends[0] in order:continue
                sub={}
                for w in order:
                    q=a+bytes([w]);pin=self.h.get(V.board(q))
                    for m in ends:
                        if m!=w and (not pin or pin[0]==m) and V.in_area(m,q) and V.check_action(self.r,q,m)==[]:
                            sub[w]=('t',m);break
                if len(sub)==len(order):
                    t=('g',b,tuple(order),sub)
                    V.verify_phase(self.r,V.plan_json(p,t),p,4,self.frozen,self.h,max_ply=35)
                    self.extra['width_only_end']+=1
                    return t
            self.extra['no_finish']+=1
            if len(self.endmemo)<18000:self.endmemo[k]=None
            return None
        def phase_search(self,p,depth):
            if self.enabled and len(p) in (32,34) and depth>0 and time.monotonic()<=self.dead:
                key=V.board(p)
                if key in self.memo:return self.memo[key]
                t=self.last_three(p)
                if t is not NotImplemented:
                    return self.hold(p,t) if t else None
            return super().phase_search(p,depth)
        def cheap_children(self,a,white):
            if not self.enabled:return super().cheap_children(a,white)
            # At B33/B35 skip the 5000-node auxiliary engine search. Treat
            # a child as closed only with an explicit checked witness.
            if len(a) in (31,33):
                out={}
                self.tx['requests']+=len(white)
                for w in white:
                    q=a+bytes([w]);k=V.board(q)
                    t=self.memo.get(k)
                    if not t:
                        t=self.last_three(q)
                        if t is NotImplemented:continue
                        if t:self.hold(q,t)
                    if t and t[0] in ('v','t') and self.short_leaf(q,t):out[w]=t
                self.tx['resolved']+=len(out)
                return out
            return super().cheap_children(a,white)
        def exact_prior(self,p):
            if self.enabled and self.pool:
                k=V.board(p).hex()
                if k in self.pool:
                    try:
                        import ledger
                        t=ledger.replay(V,self,p,self.pool)
                        if t:
                            self.extra['ledger_replayed']+=1
                            return t
                    except (ValueError,KeyError,TypeError,IndexError,OverflowError):
                        self.extra['ledger_declined']+=1
            return super().exact_prior(p)
        def hold(self,p,t):
            if self.enabled and export and t[0]=='g' and len(self.exports)<8500:
                self.exports[V.board(p).hex()]=(p,t)
            return super().hold(p,t)
        def _log_tx(self,phase):
            super()._log_tx(phase)
            V.report(dict(event='advance-v42',root=V.seq(self.p),phase=phase,metrics=dict(self.extra),pending=len(self.exports)))
        def done(self):
            try:
                if export and self.enabled and self.exports:
                    import ledger
                    ledger.save(V,self)
            finally:super().done()
    return Advanced
