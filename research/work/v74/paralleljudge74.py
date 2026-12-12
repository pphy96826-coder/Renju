"""Use several copies of the unchanged dual referee to prefetch identical requests.
The original issue() still traverses the graph and inspects every reply and frozen rank.
"""
from drive74 import *
from concurrent.futures import ThreadPoolExecutor
def collect(p,t):
    g=V.plan_json(p,t)
    todo=[];seen=set()
    def walk(q,i):
        if i in seen:return
        seen.add(i);x=g['nodes'][i]
        if 'vcf' in x:
            todo.append((q,{'lines':[x['vcf']]}));return
        if 'black' in x:
            b=x['black'];todo.append((q,{'black':b}))
            for w in x.get('order',[]):walk(q+bytes([b,w]),x['white'][str(w)])
    walk(p,0);return todo
def request_key(q,kw):
    # Match full chronological input, not a board hash. The underlying binary
    # is allowed to check the entire path leading to each individual node.
    if set(kw)=={'lines'} and len(kw['lines'])==1:return (q,1,tuple(kw['lines'][0]))
    if set(kw)=={'black'}:return (q,0,kw['black'])
    return None
def send(items):
    r=Referee()
    try:
        rows=[]
        for j in range(0,len(items),192):
            batch=items[j:j+192]
            vals=V.ask_many(r,batch)
            require(len(vals)==len(batch),'short judge batch')
            for (q,kw),v in zip(batch,vals):
                key=request_key(q,kw)
                require(key is not None and isinstance(v,dict),'invalid referee response')
                rows.append((key,v))
        return rows
    finally:r.close()
class Prepared:
    def __init__(self,r,table):
        self.r=r;self.table=table;self.hit=0;self.miss=0
    def ask(self,q,**kw):
        key=request_key(q,kw)
        if key in self.table:
            self.hit+=1
            return self.table[key]
        self.miss+=1
        return self.r.ask(q,**kw)
    def __getattr__(self,name):
        return getattr(self.r,name)
def issue(u,p,t,n):
    start=time.monotonic()
    req=collect(p,t)
    if len(req)<190 or n<2:return u.issue(p,t)
    n=min(n,1+len(req)//128)
    with ThreadPoolExecutor(max_workers=n) as executor:
        table={k:v for group in executor.map(send,[req[i::n] for i in range(n)])for k,v in group}
    require(len(table)==len(req),'duplicate referee request')
    old=u.r
    proxy=Prepared(old,table)
    now=time.monotonic()
    try:
        u.r=proxy
        result=u.issue(p,t)
    finally:u.r=old
    print('JUDGE',p.hex(),n,len(table),proxy.hit,proxy.miss,round(now-start,3),round(time.monotonic()-now,3),flush=True)
    return result
def test():
    h='706162537e54'
    graph=read(D74/'claims'/(h+'.json'));p=bytes.fromhex(h)
    class Signed:pass
    obj=Signed()
    obj.rank={(h[:4],bytes.fromhex(k)):v for k,v in required(V,graph['graph']).items()}
    repair8.profile=bytes.fromhex(ident8());repair8.forest=obj;repair8.STORE=DB74
    out=[]
    with local70() as u:
        t=V.from_json(graph['graph'])
        for n in (8,1):
            start=time.monotonic();result=issue(u,p,t,n);dt=time.monotonic()-start
            require(result==graph,'different graph')
            out.append(dict(n=n,seconds=dt,digest=result['digest'],nodes=result['nodes']))
            print('OK',out[-1],flush=True)
        # Corrupt a VCF to replay an occupied move, retaining a well-formed graph.
        import copy
        bad=copy.deepcopy(graph['graph'])
        leaf=next(z for z in bad['nodes'] if 'vcf' in z)
        leaf['vcf'][0]=p[0]
        wrong=V.from_json(bad)
        try:issue(u,p,wrong,8)
        except (ValueError,RuntimeError,AssertionError) as exc:print('REJECTED',type(exc).__name__,str(exc)[:80],flush=True)
        else:raise ValueError('accepted occupied move')
    atomic(D74/'judge-bench.json',out)
if __name__=='__main__':test()
