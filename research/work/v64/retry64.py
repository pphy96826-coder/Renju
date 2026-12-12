"""Test redirected moves on their exact destination boards. The 50 percent threshold is strict."""
from live64 import *
from bench64 import setup64
def retry(item):
    g,r=item
    p=bytes.fromhex(g['p']);b=r['move']
    require(b not in g['exclude'],'stale')
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Repair(td);u.reset();u.depth=len(p);u.deadline=time.monotonic()+20
        try:
            d=u.check(p,b,u.deadline,r.get('pv') or [])
            claim=None
            if d and d['closed']:claim=u.issue(p,u.lookup(p))
            print('RETRY',seq(p),seq([b]),d and d['missing'],claim and claim['nodes'],flush=True)
            return dict(p=p.hex(),b=b,d=d,claim=claim)
        finally:u.close()
def run():
    f=setup64();items=[]
    for g in read(HOME64/'redirect.json')['queue']:
        if not any(t['why']=='active' for t in g['cases']):continue
        for r in g['options']:
            if r['state']=='tested' and r['rate']>=.50:items.append((g,r))
    with mp.get_context('fork').Pool(6) as pool:res=pool.map(retry,items,chunksize=1)
    atomic(HOME64/'retry.json',dict(base=HASH63,rows=res))
    print('END RETRY',len(res),flush=True)
if __name__=='__main__':run()

