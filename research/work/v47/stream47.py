"""Streaming canonical proof hash. No dependence on a hashed position alone."""
from map47 import *
import hashlib,resource
def mask(p):return sum(1<<m for m in p)
def virtual(p,t):
    """Hash expanded nodes in canonical order while keeping only compact branching nodes in memory."""
    ensure(len(p)%2==0 and len(set(p))==len(p) and max(p)<225)
    size={};leaf={}
    def count(q,x):
        ensure(len(q)<35)
        if 'vcf' in x:
            l=x['vcf'];ensure(set(x)=={'vcf'} and l and len(q)+2*len(l)-1<=35)
            ensure(all(type(m)==int and 0<=m<225 and m not in q for m in l) and len(set(l))==len(l))
            return 1
        m=x['black'];ensure(type(m)==int and 0<=m<225 and m not in q)
        if 'subs' not in x:
            ensure(x==dict(black=m,terminal='B five'));return 1
        ensure(set(x)=={'black','groups','subs'})
        a=q+bytes([m]);free=((1<<225)-1)^mask(a);n=1
        ensure(len(a)+1<35)
        for w,u in x['subs'].items():
            i=int(w);ensure(str(i)==w and 0<=i<225 and (free>>i)&1)
            free^=1<<i;n+=count(a+bytes([i]),u)
        for l,h in x['groups']:
            b=int(h,16);ensure(b>0 and b&free==b and l and len(a)+2*len(l)<=35)
            ensure(all(type(i)==int and 0<=i<225 and i not in a and not b>>i&1 for i in l) and len(set(l))==len(l))
            free^=b;n+=b.bit_count();leaf.setdefault(tuple(l),cl.js(dict(vcf=l))+b',')
        ensure(not free)
        size[id(x)]=n
        return n
    n=count(p,t)
    meta=cl.js(compile_doc(p,dict(black=0,terminal='B five'))).split(b'{"black":0,"terminal":"B five"}')
    ensure(len(meta)==2)
    h=hashlib.sha256(meta[0]);i=0
    def emit(x):
        nonlocal i
        start=i;i+=1
        if not 'subs' in x:
            h.update(cl.js(x)+(b',' if i<n else b''));return
        ws={};j=i
        for w,u in x['subs'].items():
            ws[w]=j;j+=size.get(id(u),1)
        runs=[]
        for l,raw in x['groups']:
            b=int(raw,16)
            for w in points(b):
                ws[str(w)]=j;j+=1
            runs.append((leaf[tuple(l)],b.bit_count()))
        ensure(start+size[id(x)]==j)
        h.update(cl.js(dict(black=x['black'],white=ws))+b',')
        for child in x['subs'].values():emit(child)
        for item,total in runs:
            i+=total;v=item*total;h.update(v[:-1] if i==n else v)
        ensure(i==j)
    emit(t);ensure(i==n);h.update(meta[-1])
    return h.hexdigest(),n

def ensure(v):
    if not v:raise ValueError('invalid compact policy')
def selftest():
    result={}
    for w in moves('A15 I8 E6 G8'):
        q=P7+bytes([w]);z=read(PROOFS/(str(w)+'.json'));t=readproof(w)
        tic=time.monotonic();h,n=virtual(q,t);elapsed=time.monotonic()-tic
        require(n==z['n'] and h==z['digest'],'different digest')
        result[co(w)]=dict(nodes=n,digest=h,seconds=elapsed,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        print(co(w),n,round(elapsed,3),result[co(w)]['rss'])
        if co(w)=='I8':
            t['subs'].pop(next(iter(t['subs'])))
            try:virtual(q,t)
            except ValueError:pass
            else:raise ValueError('accepted omission')
    for k in ('c6','g10'):
        q=MAPS[k]+moves('A15')
        r=Referee()
        try:
            pins=V.proof_pins(True)
            require(not V.valid(q) and legal47(q,r,pins),'white outside')
            require(not legal47(q[:-1]+q[:1],r,pins),'occupied')
            require(not legal47(q[:-1]+bytes([225]),r,pins),'pass')
        finally:r.close()
    atomic(HOME47/'stream.json',dict(rows=result,passed=True,source=sha(Path(__file__).read_bytes()).hex()))
if __name__=='__main__':selftest()
