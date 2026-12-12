"""Retain a bounded number of descendants after live exact_prior accepted an entire plan."""
from graph43 import *
def retain(memo,p,t,limit):
    if not t or t[0]!='g' or limit<=0:return 0
    todo=collections.deque([(p,t)]);seen=set();count=0
    while todo and count<limit:
        q,x=todo.popleft();key=board(q)
        if key in seen:continue
        seen.add(key)
        # Keep the preexisting policy on collision, including transpositions.
        if q!=p and key not in memo:
            memo[key]=x;count+=1
        if x[0]=='g':
            for w,ch in x[3].items():todo.append((q+bytes([x[1],w]),ch))
    return count
def attach(base):
    class Warm(base):
        def exact_prior(self,p):
            t=super().exact_prior(p)
            if t and t[0]=='g' and hasattr(self,'gstats'):
                n=retain(self.memo,p,t,12000-self.gstats['retained_descendants'])
                self.gstats['retained_descendants']+=n
            return t
    return Warm
def ident():return sha(Path(__file__).read_bytes()).hex()
def test():
    from paired43 import ReadGraph
    db=ReadGraph(4,35);r=Referee()
    try:
        z=max((z for z in read(Y/'selected-proofs.json') if z['cap']==35),key=lambda z:z['checked'])
        p=bytes(z['graph']['path']);ranks=z['ranks']
        class Base:
            def __init__(self):
                self.gstats=collections.Counter();self.memo={}
            def exact_prior(self,q):
                t,src=db.fetch(r,q,ranks,False,False)
                require(src=='exact','exact match')
                return t
        worker=attach(Base)()
        root=worker.exact_prior(p)
        require(root and root[0]=='g' and worker.gstats['retained_descendants']>0,'root')
        children=[p+bytes([root[1],w]) for w in root[2]]
        size=len(worker.memo)
        require(size==z['checked']-1 and board(p) not in worker.memo,'unique descendants')
        def check(q,t):
            return verify(r,q,V.plan_json(q,t),4,ranks,db.pins,35)
        start=time.monotonic();cold=[Base().exact_prior(q) for q in children];elapsed=time.monotonic()-start
        scratch={board(children[0]):'existing'}
        require(retain(scratch,p,root,2)==2 and scratch[board(children[0])]=='existing' and len(scratch)==3,'budget and collisions')
        saved=worker.memo;start=time.monotonic();hot=[saved[board(q)] for q in children];lookup=time.monotonic()-start
        counts=[check(q,t) for q,t in zip(children,hot)]
        require(all(check(q,t)>0 for q,t in zip(children,cold)),'reference')
        bad=dict(ranks);bad.clear()
        denied,_=db.fetch(r,p,bad,False,False)
        require(denied is None,'missing ranks')
        require(not retain({},p,None,2) and not retain({},p,root,0),'empty case')
        out=dict(path=seq(p),source=ident(),parent_nodes=z['checked'],warm_descendants=size,verified_children=counts,
            cold_child_replays=round(elapsed,6),warm_child_lookup=round(lookup,7),budget_guard=True,prefix_guard=True,ok=True)
        atomic(Y/'warm43.json',out);print(js(out))
    finally:r.close();db.close()
if __name__=='__main__':test()
