"""Acyclic joins on exact positions. Preserve only supportable edges and check the finished proof before exporting."""
from solve50 import *
from collections import defaultdict,Counter
def consume(f,labels):
    supplements(f)
    profile=repair8.profile
    actions=defaultdict(dict);found=set();credit=Counter()
    def ingest(p,t):
        k=rt(p)
        if k in found:return
        found.add(k)
        if k not in f.trees:
            f.trees[k]=t;credit['positive']+=1
        if t[0]=='g':
            a=p+bytes([t[1]])
            for w,child in t[3].items():ingest(a+bytes([w]),child)
    def offer(p,b,order,v):
        a=p+bytes([b]);k=rt(a);prior=f.rank.get(k,[])
        require(len(order)==8 and prior[:8]==order,'rank mismatch '+seq(a))
        d=actions[rt(p)]
        if b not in d or d[b]['v']>v:d[b]=dict(a=a,ws=order,v=v)
    for file in ['level6.json','level8.json']:
        for x in read(U/file):
            p=bytes.fromhex(x['p'])
            for d in x['options']:
                if d['ws']:offer(p,d['b'],d['ws'],d['estimate'])
    for label in labels:
        for r in pack(label):
            for x in r['proofs']:
                g=x['graph'];q=bytes(g['path']);rank=required(V,g)
                require(x['digest']==validate8(g,rank,profile,35).hex() and x['nodes']==len(g['nodes']) and q.startswith(bytes.fromhex(r['path'])),'bad claim')
                require(all(f.rank[(q[:2].hex(),bytes.fromhex(k))][:8]==v for k,v in rank.items()),'unfrozen')
                ingest(q,V.from_json(g))
            for d in r['gaps']:
                a=bytes.fromhex(d['a'])
                offer(a[:-1],a[-1],d['ws'],d.get('value',100))
    return actions,credit
def attach(u,p,b,ws):
    a=p+bytes([b]);kids={};todo=[]
    require(u.rank8(p,b)==ws,'invalid rank')
    for w in ws:
        q=a+bytes([w]);child=u.direct(q)
        if child:kids[w]=child
        else:todo.append(w)
    if todo:return None,todo
    return ('g',b,tuple(ws),kids),[]
def rebuild(f,labels,show=False):
    actions,credit=consume(f,labels);charts={};order={};joined={}
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            for k,options in sorted(actions.items(),key=lambda t:-len(t[0][1])):
                if k in f.trees:continue
                out=[]
                for d in sorted(options.values(),key=lambda d:d['v']):
                    a=d['a'];p=a[:-1];b=a[-1]
                    t,miss=attach(u,p,b,d['ws'])
                    if t:
                        # All connected children become part of the eventual original referee replay.
                        f.trees[k]=t;joined[k]=p;credit['joined']+=1;break
                    out.append(dict(a=a,v=d['v'],ws=d['ws'],miss=miss))
                if k not in f.trees:
                    require(out,'missing choice')
                    charts[k]=sorted(out,key=lambda d:(d['v']>36-len(d['a']),len(d['miss'])+min(40,d['v'])*.3,d['v']))
            for q in targets():
                if rt(q) in f.trees:continue
                if rt(q) in charts:continue
                raise ValueError('lost target')
            if show:print('INDEX',dict(credit),len(charts),flush=True)
        finally:u.close()
    return charts,joined
def frontier(f,p,charts,limit=1500):
    req={};waiting=[];seen=set();stack=[p]
    while stack:
        q=stack.pop();k=rt(q)
        if k in seen or k in f.trees:continue
        seen.add(k)
        if len(seen)>limit:raise ValueError('branch explosion')
        if k not in charts:req[k]=q;continue
        d=charts[k][0];a=q+bytes([d['a'][-1]])
        waiting.append((a,len(d['miss'])))
        for w in d['miss']:stack.append(a+bytes([w]))
    return list(req.values()),waiting
def inspect(f,labels,name):
    charts,joined=rebuild(f,labels,True);plans={};solved=[]
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            for p in targets():
                req,parents=frontier(f,p,charts)
                if not req:
                    require(rt(p) in f.trees,'unresolved')
                    x=u.issue(p,f.trees[rt(p)]);solved.append(x)
                    print('VERIFIED6',seq(p),x['nodes'],flush=True)
                else:
                    plans[p.hex()]=dict(todo=[q.hex() for q in req],parents=[[q.hex(),size] for q,size in parents])
                    print('NEED',seq(p),co(parents[0][0][-1]),len(req),len(parents),Counter(len(q) for q in req),flush=True)
        finally:u.close()
    folder=U/name;folder.mkdir(exist_ok=True)
    atomic(folder/'plan.json',plans)
    (folder/'closed.json.gz').write_bytes(gzip.compress(js(solved).encode(),mtime=0))
    return charts,plans
def prev(labels):
    for i in range(240):
        if all((U/v/'summary.json').exists() for v in labels):return
        require(safe(),'stopped');time.sleep(1)
    raise RuntimeError('prerequisite batch not finished')
if __name__=='__main__':
    prev(['first'])
    f=faster();charts,plans=inspect(f,['first'],'stage1')
    todo={}
    for h,v in plans.items():
        p=bytes.fromhex(h)
        if co(p[1])!='F10':continue
        for x in v['todo']:
            q=bytes.fromhex(x);todo[rt(q)]=q
    todo=sorted(todo.values(),key=lambda q:(len(q),q))
    if todo:work(f,'second',todo[:100],{},11,1400,14)
