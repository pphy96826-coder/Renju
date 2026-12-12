"""Rebuild translated strategies, and seek exactly the replies missing on each destination."""
from share57 import *
from parallel56 import issue_group
def main():
    guard57()
    f=resume56();db=HOME57/'mapped.sqlite'
    require(db.exists(),'mapping not complete')
    repair8.STORE=seed50.stitch8.STORE=db;supplements(f)
    repair51.HOME51=HOME57;seal51.live=live57;solve50.safe=live57
    grow(f)
    roots=[bytes.fromhex(h) for h in read(HOME57/'mapped.json')['targets']]
    orig={rt(p) for p in f.frontier()};side={p[:5] for p in roots if rt(p) not in orig and rt(p) not in f.gaps}
    side.add(moves('H8 F10 J8 E9 I8'))
    with tempfile.TemporaryDirectory(dir=HOME57) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=ParallelPlan(f,u);history56(f,w)
            for label in read(HOME56/'joint.json')['inputs']:w.ingest(str(HOME56/label))
            w.ingest(str(HOME57/'mapped-replay'))
            for a in sorted(side):
                p=a[:4];old=next(z for z in read(HOME53/'alternates.json') if z['p']==list(p) and z['b']==a[4])
                require(f.rank[rt(a)][:8]==old['ws'],'alternate drift')
                blob=(HOME53/old['file']).read_bytes()
                require(old['file'].endswith(sha(blob).hex()+'.json.gz'),'corrupt alternate')
                for claim in json.loads(gzip.decompress(blob)):
                    g=claim['graph'];q=bytes(g['path']);req=required(V,g)
                    require(q[:-1]==a and q[-1] in old['solved'] and validate8(g,req,repair8.profile,35).hex()==claim['digest'],'invalid previous child')
                    require(all(f.rank[(q[:2].hex(),bytes.fromhex(k))][:8]==r for k,r in req.items()),'changed order')
                    f.trees.setdefault(rt(q),V.from_json(g))
                for v in old['ws']:
                    q=a+bytes([v])
                    if not u.lookup(q) and q not in roots:roots.append(q)
            w.positions=roots;w.tried.clear();labels=['mapped-replay']
            complete={}
            for i,(sec,cap) in enumerate([(5,100),(6,99),(7,88),(9,80),(11,72),(0,0)]):
                guard57();todo=w.examine()
                for a in sorted(side):
                    p=a[:4];k=rt(p)
                    if k in complete:continue
                    d=step(u,p,a[4])
                    require(d and d['ws']==f.rank[rt(a)][:8],'missing route')
                    if not d['miss']:
                        plan=('g',a[4],tuple(d['ws']),{v:u.lookup(a+bytes([v])) for v in d['ws']})
                        complete[k]=u.issue(p,plan)
                        print('ALTERNATE',seq(a),complete[k]['nodes'],flush=True)
                tag='fill-issued'+str(i);repair51.receipt(w.claims,tag)
                branch='fill-alt'+str(i);repair51.receipt(complete,branch)
                atomic(HOME57/'fill.json',dict(base=HASH56,profile=ident8(),inputs=labels,labels=[tag],alt=branch,
                     todo={p.hex():[q.hex() for q in qs] for p,qs in todo.items()}))
                print('FILL',i,len(w.claims),len(complete),[(seq(p),len(qs)) for p,qs in todo.items()],flush=True)
                if not sec or not todo:break
                jobs={}
                def bycost(p):
                    return (sum(1+2*w.tried[rt(q)] for q in todo[p])/(2 if rt(p) in orig else 1),p)
                for p in sorted(todo,key=bycost):
                    fresh=sorted([q for q in todo[p] if w.tried[rt(q)]<2 and len(q)<34],key=lambda q:(w.tried[rt(q)],-len(q),q))
                    for q in fresh:
                        if len(jobs)<cap:jobs.setdefault(rt(q),q)
                if not jobs:break
                t='fill-work'+str(i);folder=HOME57/t
                if not (folder/'summary.json').exists():
                    solve50.Adaptive=Shared
                    work(f,str(folder),list(jobs.values()),{},sec,450,8)
                require(read(folder/'plan.json')['tasks']==[p.hex() for p in jobs.values()],'changed tasks')
                w.ingest(str(folder));labels.append(t)
            print('END FILL',len(w.claims),len(complete),flush=True)
        finally:u.close()
if __name__=='__main__':main()
