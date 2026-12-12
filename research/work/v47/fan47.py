"""Incremental reverse dependencies over a fixed AND/OR graph. Produces search hints only.
Each edge needs all four distinct White children. A Black parent needs any one such edge.
No conclusions of loss and no writes to the database."""
from collections import defaultdict,deque,Counter
from time import perf_counter
class Fan:
    def __init__(self,rows):
        parent=defaultdict(list);arcs=[];seen=set()
        for k,b,ws,kids in rows:
            pair=(k,b)
            if pair in seen:raise ValueError('duplicate OR alternative')
            seen.add(pair)
            if len(kids)!=4 or len(set(kids))!=4 or len(set(ws))!=4 or any(len(c)!=len(k)+2 for c in kids):raise ValueError('invalid edge')
            for c in kids:parent[c].append(len(arcs))
            arcs.append((k,b,tuple(ws),tuple(kids)))
        self.rev=parent;self.arcs=arcs;self.closed=set();self.solved=[0]*len(arcs)
    def add(self,items):
        queue=deque(items);activated=[]
        while queue:
            key=queue.popleft()
            if key in self.closed:continue
            self.closed.add(key)
            for i in self.rev.get(key,()):
                self.solved[i]+=1
                if self.solved[i]==4:
                    p,b,ws,kids=self.arcs[i]
                    if p not in self.closed:queue.append(p);activated.append((p,i))
        return activated
    def impact(self,seed):
        if seed in self.closed:return []
        have={seed};queue=deque([seed]);new=Counter();parents=[]
        while queue:
            for i in self.rev.get(queue.popleft(),()):
                p,b,ws,kids=self.arcs[i]
                if p in have or p in self.closed:continue
                new[i]+=1
                if new[i]+self.solved[i]==4:
                    queue.append(p);have.add(p);parents.append((p,i))
        return parents
    def rebuild(self,items):
        # Independent deep-to-shallow reference. This path is used by the tests only.
        seen=set(items)
        for p,b,ws,kids in sorted(self.arcs,key=lambda x:-len(x[0])):
            if p not in seen and all(x in seen for x in kids):seen.add(p)
        return seen
    def options(self):
        return {c for i,(p,b,ws,cs) in enumerate(self.arcs) if p not in self.closed and self.solved[i]==3 for c in cs if c not in self.closed}
def exercise():
    # Shared leaf -> two OR parents -> one parent with TWO missing children.
    a,b,c=b'a',b'b',b'c'
    u,v=b'uuu',b'vvv';q=b'qqqqq';w=range(4)
    seed=[b'aaa',b'bbb',b'11111',b'22222',b'33333']
    g=Fan([(u,1,w,[q,*seed[-3:]]),(v,2,w,[q,*seed[-3:]]),(a,3,w,[u,v,*seed[:2]]),(a,4,w,[u,v,*seed[:2]])])
    g.add(seed*2);assert len(g.impact(q))==3 and g.closed==set(seed)
    g.add([q,q]);assert g.rebuild(seed+[q])==g.closed and set([a,u,v])<=g.closed
    assert not g.impact(q) and not g.options()
    for bad in [(a,0,w,[u]*4),(a,0,w,[u,v,b'zzz',q])]:
        try:Fan([bad])
        except ValueError:pass
        else:raise AssertionError('invalid edge')
    print('PASS convergence, alternative OR edges, duplicate updates, level checks')
if __name__=='__main__':exercise()

