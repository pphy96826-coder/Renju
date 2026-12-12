"""Paired order swap. Equal edit radius and action-count budget in each arm."""
from waves50 import *
import waves50,hashlib
class Equal(Scout):
    seconds=12
def pairs(rows):
    by=defaultdict(list)
    for x in rows:
        q=bytes.fromhex(x['q'])
        if len(q)>=12:by[rt(q[:-1])].append(x)
    samples=[]
    for k,group in by.items():
        if len(group)<2:continue
        a,b=sorted(group,key=lambda x:x['r'][-1])[:2]
        samples.append((a['q'],b['q']))
    return sorted(samples,key=lambda x:hashlib.sha256(('renju50'+x[0]+x[1]).encode()).digest())[:80]
def cross():
    checks();prefer();solve50.Adaptive=Equal
    rows=read(U/'transfer.json')['rows'];sample=pairs(rows)
    require(len(sample)==80,'sample')
    plan=dict(profile=ident8(),pairs=sample,limit=Equal.tries,guard=Equal.seconds)
    if (U/'pairs.json').exists():require(read(U/'pairs.json')==json.loads(js(plan)),'changed pairs')
    else:atomic(U/'pairs.json',plan)
    # Same initial proofs for both arms. Each half sees the same immutable
    # ranking registry. Alternate which arm runs first across the two halves.
    for label,which,first in [('s0',0,0),('w0',0,1),('w1',1,1),('s1',1,0)]:
        f=faster();waves50.live=set();guide50.library=Library(f.trees)
        for j,side in enumerate([first,1-first]):
            name='order-'+label+'-'+str(j);todo=[bytes.fromhex(pair[side]) for pair in sample[which::2]]
            checks()
            if not (U/name/'summary.json').exists():work(f,name,todo,{},14,1000,10)
            extend(f,name)
        guide50.library=None
    print('END COMPARISON')
if __name__=='__main__':cross()
