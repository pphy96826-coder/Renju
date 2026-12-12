"""Advance at most one unsolved layer beyond the best supported prefix. Unproven alternatives never close an AND node."""
from focus50 import *
class Waves:
    def __init__(self,f,u,labels):
        self.f=f;self.u=u;self.actions,_=consume(f,labels)
        self.issued={};self.arms={};self.used=set()
        for label in labels:
            for x in pack(label):self.used.add(rt(bytes.fromhex(x['path'])))
    def analyze(self,p,full=False):
        k=rt(p)
        if self.u.lookup(p):return []
        if k in self.arms:return self.arms[k]
        opts=[]
        for d in sorted(self.actions.get(k,{}).values(),key=lambda x:x['v']):
            a=d['a'];b=a[-1];ws=d['ws'];miss=connect(self.f,self.u,p,b,ws)
            if not miss:self.arms[k]=[];return []
            opts.append(dict(b=b,estimate=d['v'],ws=ws,miss=miss))
        self.arms[k]=weighted(p,opts)
        return self.arms[k]
    def expand(self,p,deep=0):
        # A child with a complete proof is valid at any matching board within this opening.
        # Follow the best provisional attack. Visit alternatives only on failure.
        k=rt(p);t=self.u.lookup(p)
        if t:return []
        opts=self.analyze(p)
        if self.u.lookup(p):return []
        if not opts or k not in self.used and len(p)>=10 and not deep:return [p]
        best=[];bestscore=None
        for i,d in enumerate(opts):
            a=p+bytes([d['b']]);v=d['estimate'];todo=[]
            if i and best and (len(p)<10 or (v>35-len(p) and bestscore<=45)):break
            for w in d['miss']:
                q=a+bytes([w]);todo.extend(self.expand(q,deep))
            if not todo:
                miss=connect(self.f,self.u,p,d['b'],d['ws'])
                require(not miss,'stale edge')
                return []
            todo=list({rt(q):q for q in todo}.values())
            price=min(v,75)+2.2*len(todo)+0.5*max(len(q)-len(p) for q in todo)+sum(50 for q in todo if len(q)>=34)
            if bestscore is None or price<bestscore:
                best=todo;bestscore=price
        require(best,'no open tasks')
        return best
    def certify(self,p):
        k=rt(p)
        if k not in self.issued:
            self.issued[k]=self.u.issue(p,self.u.lookup(p))
            print('CHECK',seq(p),self.issued[k]['nodes'],flush=True)
    def frontier(self,positions):
        todo={};stats={};touched=set()
        for p in positions:
            pending=self.expand(p)
            if pending:
                todo[p.hex()]=[q.hex() for q in pending]
                print('TODO',seq(p),len(pending),dict(Counter(map(len,pending))),flush=True)
            else:self.certify(p)
            touched.add(p[:4])
        for p in sorted(touched):
            a,={q[:5] for q in positions if q.startswith(p)};ws=self.f.rank[rt(a)]
            miss=connect(self.f,self.u,p,a[-1],ws)
            stats[seq(p)]=seq(miss)
            if not miss:self.certify(p)
        return todo,stats
def wave(labels,stage,batchname=None,limit=120,sec=14,ms=2350,num=14):
    prev(labels);f=faster();prefer()
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Waves(f,u,labels)
            todo,stats=w.frontier(list(roots50(f)))
            folder=U/stage;folder.mkdir(exist_ok=True)
            require(not (folder/'index.json').exists(),'published already')
            blob=gzip.compress(js(list(w.issued.values())).encode(),mtime=0)
            (folder/'proved.json.gz').write_bytes(blob)
            atomic(folder/'index.json',dict(profile=ident8(),labels=labels,todo=todo,left=stats,
                proofs={seq(bytes(x['graph']['path'])):x['digest'] for x in w.issued.values()},hash=sha(blob).hex()))
            print('LEFT',stats,flush=True)
        finally:u.close()
    jobs={}
    for h,sub in sorted(todo.items(),key=lambda z:len(z[1])):
        for a in sorted(sub,key=lambda q:(len(q),q)):
            q=bytes.fromhex(a)
            if len(q)<34:jobs.setdefault(rt(q),q)
    if jobs and batchname:work(f,batchname,list(jobs.values())[:limit],{},sec,ms,num)
if __name__=='__main__':wave(['first','second','probe10'],'stage10','probe12')

