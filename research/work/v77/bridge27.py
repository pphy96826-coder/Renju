"""Only after the eight-source check and initial transfer. Fill uncovered leaves on their actual board."""
from next78 import *
from transfer78 import transfer as tr
from transfer78.verify import audit as audit_one
from checklocks import must
from collections import Counter
import gzip
NEW=DATA/'improved78'
class Plus(tr.Source):
    def __init__(self):
        super().__init__()
        self.available={}
    def candidates(self,q):
        key=tr.reader.key(q)
        if key in self.available:yield 'fresh-checked',self.available[key]
        yield from super().candidates(q)
def fast(q):
    # Never reuse a score. Return a full tactical witness; caller replays on the target.
    from seven import query
    for d,b,s in [(17,58000,9),(19,260000,12),(19,740000,15)]:
        t,c=query(q,min(d,35-len(q)),b,s,must(q))
        if t:return tr.reader.key(q),t
    return tr.reader.key(q),None
def repair(w):
    p=opening(w)
    f=DEST/('-'.join(map(name,p))+'.routes.json')
    old=readfile(f)
    r=apply(extra,p,[x for x in range(225)if x not in p],NEW,1,8)
    require(r['scope']==222 and r['untested']==0 and all(not v['absolute_bound'] or r['routes'][k]['absolute_bound'] for k,v in old['routes'].items()),'regression')
    return name(w),r['verified'],r['unresolved'],r['seconds']
def run():
    global extra
    tag,ps,missing=snapshot()
    require(not missing,'source not ready')
    summary=readfile(DEST/'summary.json')
    require(summary['source']==tag and summary['reviewed']==27 and not summary['untested'],'initial batch not ready')
    pending=[w for w in REPS if name(w)in summary['roots']]
    require(len(pending)==27,'wrong orbit list')
    NEW.mkdir(exist_ok=True)
    extra=Plus()
    positions={}
    for w in pending:
        p=opening(w)
        d=readfile(DEST/('-'.join(map(name,p))+'.routes.json'))
        for r in d['routes'].values():
            for g in r['gaps']:
                q=bytes.fromhex(g['q'])
                positions[tr.reader.key(q)]=q
    print('checking physical gaps',len(positions),flush=True)
    from seven import query
    with mp.get_context('fork').Pool(112)as pool:
        for k,t in pool.imap_unordered(fast,positions.values(),chunksize=3):
            if t:extra.available[k]=t
    print('fresh witnesses',len(extra.available),flush=True)
    with mp.get_context('fork').Pool(27)as pool:
        done={}
        for root,n,g,s in pool.imap_unordered(repair,pending):
            done[root]=dict(verified=n,pending=g,seconds=s)
            closed=sum(z['verified']==222 for z in done.values());count=sum(z['verified']for z in done.values())
            write(NEW/'summary.json',dict(source=tag,total=27,reviewed=len(done),roots=done,closed_roots=closed,verified=count,target=5994,untested=222*(27-len(done)),unresolved=len(done)*222-count,complete=closed==27 and count==5994))
            print(root,n,g,s,flush=True)
if __name__=='__main__':run()
