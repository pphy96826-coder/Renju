from push78 import *
from try78 import quiet,trial
import guided78,flow,orient
from functools import lru_cache
import traceback
@lru_cache(64000)
def align(bs):
    vals=[bytes(sorted(bs.translate(t)))for t in T]
    a=min(vals)
    return a+b'\xff',tuple(i for i,b in enumerate(vals) if a==b)
def quickcanon(q):
    k,opts=align(bytes(sorted(q[::2])));ws=q[1::2]
    if len(opts)==1:
        i=opts[0];return k+bytes(sorted(ws.translate(T[i]))),i
    return min((k+bytes(sorted(ws.translate(T[i]))),i) for i in opts)
def install():
    for q in ordered(report('p782')):
        need(quickcanon(q)==canon(q),'canonical drift')
    flow.canon=orient.canon=quickcanon
def mark(g,tag):
    refresh(g);g.report(tag)
    d=report(tag);v=dependencies(d)
    print('NOW',tag,len(v),dict(Counter(map(group,v))),len(set().union(*v.values())),round(time.monotonic()-begin_at,1),flush=True)
    return d
def tips(d,groups,cap,maxq):
    deps=dependencies(d);needed=set().union(*(v for q,v in deps.items()if group(q)in groups and len(v)<=cap))
    v=[q for q in queue(d,500)if quickcanon(q)[0]in needed]
    return [q for q in v if len(q)<30][:maxq]
def guided(g,q,rank,count):
    pr=[r[0] for r in rank.get(q.hex(),[])]
    hist=guided78.lookup(q)
    ops=list(dict.fromkeys([*pr[:2],*hist[:4],*pr[2:],*gate(q,count+6),*hist[4:]]))
    choices=[]
    for b in ops:
        a=q+bytes([b])
        if a not in g.gaps and reply_mask(a)is not None:choices.append(a)
        if len(choices)>=count:break
    return choices
def fix(job):
    q=job;t,c=query(q,19,750000,14,must(q))
    if t and guard(q,t):return q.hex(),t,c
    t,z=quiet(q,19,cap=700000,width=8,prep=1,quiet=6)
    c+=z['ticks']
    if t and guard(q,t):return q.hex(),t,c
    t,z=raw(q,19,1600000,42,width=5);c+=z['ticks']
    return q.hex(),t if t and guard(q,t)else None,c
def repair(g,acts,doc,pool,n,tag,limit=6):
    by={};cand={}
    for a in acts:
        if not g.proof(a[:-1])and len(g.gaps[a])<=limit:
            by[a]=set()
            for w in g.gaps[a]:
                q=a+bytes([w]);k=quickcanon(q)[0]
                by[a].add(k);cand[k]=q
    by.update(dependencies(doc))
    out=list(execute(pool,n,by,cand,fix))
    dump(OUT/('patch'+tag+'.json.gz'),out)
    for h,t,*_ in out:g.add(bytes.fromhex(h),t,'patch'+tag)
    print('FIX',tag,len(out),sum(bool(r[1])for r in out),flush=True)
class Session:
    def __init__(self,n,pool):
        self.n=n;self.pool=pool;self.d=report('p782');self.baseline=set(dependencies(self.d));self.ranks=report('ranks78')
        install();self.g=load()
        self.d=mark(self.g,'q780')
    def step(self,tag,gs,cap,width,maximum):
        g=self.g;d=self.d
        qs=tips(d,gs,cap,maximum)
        acts=[a for q in qs for a in guided(g,q,self.ranks,width)]
        if not acts:return False
        print('STEP',tag,len(qs),Counter(map(group,qs)),flush=True)
        expand78(g,acts,self.pool,tag)
        repair(g,acts,d,self.pool,self.n,tag,6)
        self.d=mark(g,tag)
        return True
    def export(self,letter):
        keys=set(dependencies(self.d));out=self.baseline-keys
        print('EXPORT',letter,len(out),flush=True)
        if out:build(self.g,'claim78'+letter,out)
        self.baseline=keys
def serve(n):
    global begin_at
    begin_at=time.monotonic()
    print('BOOT',flush=True)
    with mp.get_context('fork').Pool(n)as pool:
        s=Session(n,pool);s.export('b')
        for i in range(6):
            gs=['G11','F10','G10'] if not i%2 else ['H9','G9','H10']
            s.step('b78'+str(i),gs,16 if i%2==0 else 4,10 if not i%2 else 7,35)
            if i%2:s.export('cde'[i//2])
        print('BEFORE_NEXT',flush=True)
        # Only consume locally specified job parameters for the active solver.
        for j in range(20):
            file=OUT/('job78-%02d.json'%j)
            start=time.monotonic()
            while not file.is_file() and time.monotonic()-start<900:time.sleep(1)
            if not file.exists():break
            job=read(file)
            if job.get('stop'):break
            if job.get('hints'):s.ranks.update(report(job['hints']))
            for h in job.get('add',[]):
                for q,t,*_ in report(h):s.g.add(bytes.fromhex(q),t,h)
            if job.get('add'):s.d=mark(s.g,'apply78'+str(j))
            for i in range(job['cycles']):
                if not s.step('round78_%d_%d'%(j,i),job['groups'],job['cap'],job['width'],job['maximum']):break
            s.export('job'+str(j))
if __name__=='__main__':serve(int(sys.argv[1]))
