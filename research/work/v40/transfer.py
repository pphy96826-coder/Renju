"""Opt-in width-4 tactics. A lookup is only a suggestion; always replay."""
import sys, json, os, hashlib, time
from pathlib import Path
from collections import Counter
from functools import lru_cache

GATE='86605db65eddfbe245c7a287b8d93323309d67563e99f0758ae8102a873886a8.json.gz'

def candidates(lines, limit=96):
    ordered={}
    for line in lines:
        if line:ordered[tuple(line)]=None
    whole=list(ordered)
    for line in whole:
        for n in range(1,len(line)):
            if len(ordered)>=len(whole)+limit:return list(ordered)
            ordered.setdefault(line[:n],None)
    return list(ordered)

def load_index(V):
    base=V.W/'coverage-v40'
    seal=json.loads((base/'verified.json').read_text())
    raw=(base/'extended.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=seal['sha256']:raise ValueError('coverage checksum')
    z=json.loads(raw)
    expected=dict(gate=GATE,max_ply=35,rank_policy=V.SPINE_RULE,area='square3_line4',
                  pass_move=False,referee=hashlib.sha256(Path('course-proof').read_bytes()).hexdigest(),
                  version=40,scope='local VCF suggestions only')
    if not z['complete'] or seal['scope']!=expected or z['scope']!=expected:raise ValueError('coverage policy')
    if not V.spine_active(V.W/'width-v21') or not (V.W/'width-v21/pu-author-main-fixed-v36.enabled').is_file():
        raise ValueError('spine policy')
    index={}
    for row in z['rows']:
        a=bytes.fromhex(row['path'])
        if not a or len(a)%2!=1 or not V.valid(a):raise ValueError('bad path')
        data=index.setdefault((V.board(a),len(a)),[])
        for t,mask in row['hits']:data.append((int(mask,16),tuple(t)))
        # The original two responses are not in the bitmap. The lines remain hints.
        for t in row['lines']:data.append((sum(1<<w for w in row['order']),tuple(t)))
    if len(z['rows'])!=seal['positions']:raise ValueError('wrong count')
    return index

def decode(V,edges,p,ranks):
    seen={}
    def walk(q):
        k=V.board(q).hex()
        if k in seen:return seen[k]
        row=edges[k]
        if len(q)>32 or V.board(bytes.fromhex(row['p'])).hex()!=k:raise ValueError('invalid seed')
        b=row['b'];a=q+bytes([b]);order=row['order']
        if len(order)!=4 or order!=ranks.get(V.board(a).hex(),[])[:4]:raise ValueError('seed ranks differ')
        sub={}
        for m in order:
            t=row['leaves'].get(str(m))
            sub[m]=('v',tuple(t)) if t else walk(a+bytes([m]))
        seen[k]=('g',b,tuple(order),sub)
        return seen[k]
    return walk(p)

def make_search(V,Base,index,use_seeds=True):
    class TransferSearch(Base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.tx=Counter()
            self.seeds={}
            if use_seeds and self.width==4 and len(self.p)==2 and self.max_ply==35:
                try:
                    f=V.W/'coverage-v40'/('seeds-'+self.p.hex()+'.json')
                    obj=json.loads(f.read_text())
                    if (obj['root']==self.p.hex() and obj['width']==4 and obj['scope']['gate']==GATE):
                        self.seeds=obj['edges']
                except (OSError,ValueError,KeyError,TypeError):
                    self.tx['seed_unavailable']+=1
            self.trial={}
            self.saved_tx=0
            self.started_tx=time.monotonic()
        def xfer(self,p,opts):
            return super().xfer(p,candidates(opts))
        def _offer(self,q,t):
            if not t or len(q)%2 or len(q)+2*len(t)-1>self.max_ply:return False
            pin=self.h.get(V.board(q))
            if pin and t[0]!=pin[0]:return False
            for b in t:
                if type(b)!=int or not 0<=b<225 or b in q or not V.in_area(b,q):return False
                q+=bytes([b])
            return True
        def _check(self,q,lines):
            # A verified prefix may win before the end of its source line.
            clean=[list(t) for t in candidates(lines) if self._offer(q,t)]
            if not clean:return
            ans=self.r.ask(q,lines=clean)
            t=ans.get('vcf')
            if t and t in clean and V.vcf_within(self.r,q,t,self.max_ply):
                if tuple(t) not in lines:self.tx['shortened']+=1
                return self.mark(q,('v',tuple(t)))
        def _lookup(self,q):
            key=(V.board(q),len(q))
            if key in self.trial:return self.trial[key]
            if len(self.trial)>=24000:self.trial.clear()
            bit=1<<q[-1]
            lines=[t for mask,t in index.get((V.board(q[:-1]),len(q)-1),()) if bit&mask]
            ans=self._check(q,lines) if lines else None
            if ans:
                self.tx['index_replayed']+=1
                self.trial[key]=ans
            return ans
        def exact_prior(self,p):
            z=super().exact_prior(p)
            if z:return z
            z=self._lookup(p)
            if z:return z
            k=V.board(p).hex()
            if k not in self.seeds:return None
            try:
                t=decode(V,self.seeds,p,self.frozen)
                g=V.plan_json(p,t)
                n=V.verify_phase(self.r,g,p,self.width,self.frozen,self.h,max_ply=self.max_ply)
                if n!=self.seeds[k]['n']:raise ValueError('seed size')
                self.tx['seed_replayed']+=1
                return t
            except (ValueError,KeyError,TypeError,IndexError,OverflowError):
                self.tx['seed_declined']+=1
                return None
        def cheap_children(self,a,white):
            # Leave the native legal set, white rank order and ply gate untouched.
            self.tx['requests']+=len(white)
            out={}
            for w in white:
                q=a+bytes([w])
                z=self.memo.get(V.board(q)) or self._lookup(q)
                if z and z[0]=='v' and self.short_leaf(q,z):out[w]=z
            rest=[w for w in white if w not in out]
            if rest:
                for w,z in super().cheap_children(a,rest).items():
                    if z[0]=='v' and self.short_leaf(a+bytes([w]),z):out[w]=z
            donors=list(dict.fromkeys(z[1] for z in out.values() if z[0]=='v'))
            for w in white:
                if w in out or time.monotonic()>=self.dead:continue
                q=a+bytes([w]);k=(V.board(q),len(q))
                t=self._check(q,donors) if donors else None
                if t:self.tx['sibling']+=1
                elif len(q)>=8 and k not in self.trial and self.tx['queries']<12000:
                    self.tx['queries']+=1
                    ans=self.r.ask(q,lines=[],search=True).get('vcf')
                    # A bounded search never substitutes for the witness-only call.
                    t=self._check(q,[tuple(ans)]) if ans else None
                    self.trial[k]=t
                    if t:self.tx['new_vcf']+=1
                if t:
                    out[w]=t
                    if t[1] not in donors:donors.append(t[1])
            self.tx['resolved']+=len(out)
            return out
        def beats(self,*args,**kwargs):
            super().beats(*args,**kwargs)
            if time.monotonic()-self.saved_tx>30:
                self._log_tx('running')
        def _log_tx(self,phase):
            self.saved_tx=time.monotonic()
            V.report(dict(event='transfer-v40',root=V.seq(self.p),phase=phase,
                elapsed=round(self.saved_tx-self.started_tx,2),stats=dict(self.tx)))
        def done(self):
            try:super().done()
            finally:self._log_tx('closed')
    return TransferSearch

