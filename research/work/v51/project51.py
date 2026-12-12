"""Mirror six orientations, retaining distinctly ranked target positions and unresolved replies."""
from mirror51 import *
from pilot50 import step
from coverage import admissible
from transfer50 import Library
class Projector:
    def __init__(self,f,trees,opens,ancestry,u):
        self.f=f;self.trees=trees;self.opens=opens;self.src=ancestry;self.u=u
        self.visited=set();self.tried=0;self.edges={};self.rows=[];self.stats=Counter()
        self.lib=library
    def hints(self,p):
        q=mirrored(p)
        if not q:return []
        k=rt(q);z=self.trees.get(k);out=[]
        if k in self.opens:
            b=self.opens[k][0];out.append(('open',b,()))
        if z:out.append(('exact',move(z),z[1] if z[0]=='v' else ()))
        if len(p)>4:
            for tag,i,b,src,t in self.lib.proposals(q,[],8):
                if i==0:out.append(('near',b,t[1] if t[0]=='v' else ()))
        return out
    def walk(self,p,level=0):
        k=rt(p);u=self.u
        if u.lookup(p):return u.lookup(p)
        if not p.startswith(H9) or len(p)>34 or V.extends_white_five(p) or k in self.visited:return
        self.visited.add(k)
        if len(self.visited)>3000 or self.tried>=480:return
        if level and (t:=u.direct(p)):return t
        candidates=self.hints(p);seen=set()
        for mode,b0,line0 in candidates:
            b=mirror(b0)
            if b is None or b in p or not V.in_area(b,p):continue
            if board(p) in u.pins and u.pins[board(p)][0]!=b:continue
            if line0:
                line=[mirror(z) for z in line0]
                if None not in line and admissible(p,line,u.pins):
                    result=u.r.ask(p,lines=[line],search=False).get('vcf')
                    if result and admissible(p,result,u.pins) and V.vcf_within(u.r,p,result,35):
                        t=('v',tuple(result));u.memo[k]=t;self.stats['line']+=1;return t
            if b in seen:continue
            seen.add(b);self.tried+=1;self.stats[mode]+=1
            d=step(u,p,b)
            if not d:continue
            if d.get('terminal'):
                t=('t',b);u.memo[k]=t;return t
            a=p+bytes([b]);ws=d['ws']
            for w in d['miss']:
                if self.tried<480:self.walk(a+bytes([w]),level+1)
            kids={w:u.lookup(a+bytes([w])) for w in ws}
            missing=[w for w in ws if not kids[w]]
            edge=dict(a=a.hex(),ws=ws,miss=missing,mode=mode,value=50 if mode!='near' else 90)
            self.edges[a]=edge
            if not missing:
                t=('g',b,tuple(ws),kids);u.memo[k]=t;self.stats['complete']+=1
                return t
            if level and len(seen)>=2:break
    def emit(self,p):
        u=self.u;t=self.walk(p)
        proofs=[];done=set()
        def save(q):
            k=rt(q)
            if k in done or k in self.f.trees or not u.lookup(q):return
            x=u.issue(q,u.lookup(q));proofs.append(x);done.add(k)
        save(p)
        for a,d in self.edges.items():
            if u.lookup(a[:-1]):continue
            for w in d['ws']:save(a+bytes([w]))
        return dict(profile=ident8(),path=p.hex(),closed=bool(t),counts=self.stats,gaps=list(self.edges.values()),proofs=proofs)
def run():
    global library
    guard();f=base_result();trees,opens,ancestry=scan(f,False)
    library=Library(trees)
    jobs=[];front=set(map(rt,f.frontier()));roots=[]
    for w in f.rank[rt(H9)]:
        q=H9+bytes([w])
        if q!=mirrored(q):roots.append(q)
    for p in f.frontier()+[f.paths[k] for k in f.gaps]:
        if len(p)<=4 or not p.startswith(H9):continue
        q=mirrored(p)
        if q and rt(q)!=rt(p) and (rt(q) in trees or rt(q) in opens):jobs.append(p)
    todo=roots+jobs;folder=HOME51/'reflection';folder.mkdir(exist_ok=True)
    atomic(folder/'plan.json',dict(profile=ident8(),tasks=[p.hex() for p in todo]))
    stats=Counter()
    for p in todo:
        guard();target=folder/(p.hex()+'.json.gz')
        if target.exists():doc=json.loads(gzip.decompress(target.read_bytes()))
        else:
            with tempfile.TemporaryDirectory(dir=HOME51) as td:
                u=Local8(td);u.counts=Counter()
                try:doc=Projector(f,trees,opens,ancestry,u).emit(p)
                finally:u.close()
            target.write_bytes(gzip.compress(js(doc).encode(),mtime=0))
        d=doc['gaps'];root=next((e for e in d if bytes.fromhex(e['a'])[:-1]==p),None)
        count=sum(x['nodes'] for x in doc['proofs']);stats.update(tasks=1,solved=int(doc['closed']),certificates=len(doc['proofs']),nodes=count)
        print('MIRROR',seq(p),doc['closed'],len(doc['proofs']),count,dict(doc['counts']),'proposal',co(bytes.fromhex(root['a'])[-1]) if root else '-',seq(root['miss']) if root else '',flush=True)
    atomic(folder/'summary.json',dict(stats=stats,complete=True))
    print('END',stats,flush=True)
if __name__=='__main__':run()
