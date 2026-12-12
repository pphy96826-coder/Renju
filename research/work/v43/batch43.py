"""Batch only exact referee calls for a previously verified and hashed strategy.
The stock verifier still checks all children, book, rank, legality, turn and cap.
"""
from graph43 import *
import statistics
class Answers:
    def __init__(self,r):
        self.origin=r
        self.answers={}
    def key(self,p,kw):
        if set(kw)=={'black'}:return p,kw['black']
        if set(kw)=={'lines'} and len(kw['lines'])==1:return p,tuple(kw['lines'][0])
        return None
    def ask(self,p,**kw):
        key=self.key(p,kw)
        if key is not None and key in self.answers:return self.answers[key]
        return self.origin.ask(p,**kw)
    def prime(self,g,p):
        pending=[];seen={}
        def add(q,i):
            if i in seen:
                require(seen[i]==board(q),'bad transposition')
                return
            seen[i]=board(q)
            z=g['nodes'][i]
            if 'full' in z:return
            if 'vcf' in z:pending.append((q,dict(lines=[z['vcf']])))
            else:
                b=z['black']
                pending.append((q,dict(black=b)))
                for w,j in z.get('white',{}).items():add(q+bytes([b,int(w)]),j)
        add(p,0)
        for i in range(0,len(pending),384):
            block=pending[i:i+384]
            for (q,kw),ans in zip(block,ask_many(self.origin,block),strict=True):
                require('error' not in ans,'referee error')
                self.answers[self.key(q,kw)]=ans
def batched(r,p,g,width,ranks,pins,cap):
    if len(g['nodes'])<64 or any('full' in n for n in g['nodes']):
        return verify(r,p,g,width,ranks,pins,cap)
    for k,order in required(V,g).items():
        require(ranks.get(k,[])[:len(order)]==order,'frozen rank mismatch')
    tmp=Answers(r)
    tmp.prime(g,p)
    return verify(tmp,p,g,width,ranks,pins,cap)
def bench():
    case=max(read(Y/'selected-proofs.json'),key=lambda row:row['checked'])
    g=case['graph'];p=bytes(g['path']);pins=V.proof_pins(True)
    r=Referee();rows=[]
    try:
        for fn in [verify,batched,batched,verify,verify,batched]:
            require(room(),'STOP')
            start=time.monotonic()
            n=fn(r,p,g,4,case['ranks'],pins,35)
            require(n==case['checked'],'incorrect proof size')
            rows.append([fn.__name__,round(time.monotonic()-start,5)])
            print(rows[-1],flush=True)
        from copy import deepcopy
        def reject(g,ranks):
            try:batched(r,p,g,4,ranks,pins,35)
            except ValueError:return
            raise ValueError('corrupt proof accepted')
        reject(g,{})
        bad=deepcopy(g)
        x=next(z for z in bad['nodes'] if 'vcf' in z)
        x['vcf']=[112]
        reject(bad,case['ranks'])
        stats={tag:statistics.median(v for k,v in rows if k==tag) for tag in ['verify','batched']}
        atomic(Y/'batch43.json',dict(path=seq(p),digest=case['digest'],rows=rows,median=stats,rejected=2,checks=n))
        print(stats,flush=True)
    finally:r.close()
if __name__=='__main__':bench()
