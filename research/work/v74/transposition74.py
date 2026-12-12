"""A/B test with two actual root paths sharing their exact child boards."""
from drive74 import *
import legacy_project74,project74
def run():
    f,qs=baseline()
    left,right=[read(D74/'markers'/(h+'.json')) for h in ['706162537e54','706162546f53']]
    pairs=[(a,b) for a,b in zip(left,right) if a['token']==b['token'] and rt(bytes.fromhex(a['reached']))==rt(bytes.fromhex(b['reached']))]
    require(len(pairs)==len(left)==len(right)==2040,'sample drift')
    batch=[(bytes.fromhex(e['reached']),Short(e['token'])) for a,b in pairs[::34] for e in (a,b)]
    t=time.monotonic()
    old=legacy_project74.batchsign(batch,n=6)
    t1=time.monotonic()
    new=project74.batchsign(batch,n=6)
    t2=time.monotonic()
    require(old==new and len(new)==len(batch),'not interchangeable')
    atomic(D74/'projection-test.json',dict(equal=True,pairs=len(pairs),replayed=len(new),old=t1-t,new=t2-t1))
    print('EQUAL',len(new),t1-t,t2-t1,flush=True)
if __name__=='__main__':run()
