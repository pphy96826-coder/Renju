"""Result-aware scheduling of AND obligations for independent search workers."""
from collections import defaultdict
import heapq
class Agenda:
    def __init__(self,deps,available):
        self.left={a:len(v)for a,v in deps.items()}
        self.roots=deps
        self.users=defaultdict(set)
        self.viable=set()
        self.pending=set(available)
        self.busy=set();self.revision=defaultdict(int);self.queue=[]
        for q,keys in deps.items():
            if keys<=self.pending:self.viable.add(q)
            for k in keys:self.users[k].add(q)
        for k in self.pending:self._push(k)
    def _push(self,k):
        self.revision[k]+=1
        score=sum(1/self.left[q]**2 for q in sorted(self.users[k]) if q in self.viable)
        heapq.heappush(self.queue,(-score,-len(self.users[k]),-len(k),bytes(255-x for x in k),self.revision[k],k))
    def next(self):
        while self.queue:
            *_,rev,k=heapq.heappop(self.queue)
            if k in self.pending and self.revision[k]==rev:
                self.pending.remove(k);self.busy.add(k)
                return k
        return None
    def observe(self,k,success):
        self.busy.remove(k)
        changed=set()
        for q in self.users[k]&self.viable:
            if success:self.left[q]-=1
            else:self.viable.discard(q)
            changed.update(self.roots[q])
        for other in changed&self.pending:self._push(other)
def execute(pool,workers,deps,candidates,worker):
    """Refresh priorities on completion, with at most one in-flight job per worker."""
    from queue import Queue
    queue=Agenda(deps,candidates)
    replies=Queue()
    while queue.pending or queue.busy:
        while queue.pending and len(queue.busy)<workers:
            k=queue.next()
            pool.apply_async(worker,(candidates[k],),callback=lambda r,k=k:replies.put((k,r)),error_callback=lambda e:replies.put((None,e)))
        k,r=replies.get()
        if k is None:raise r
        queue.observe(k,bool(r[1]))
        yield r
