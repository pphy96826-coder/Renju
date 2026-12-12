"""Matched root budgets. Separate cold engines. A single common, fresh judge for each distinct move after White #1."""
from swing63 import *
def compare(input):
    index,r=input;p=bytes.fromhex(r['p']);budgets=[148 if len(p)<=12 else 112,1200]
    result={};tests={}
    for ms in budgets[::1 if index%2==0 else -1]:
        with tempfile.TemporaryDirectory(dir=HOME63) as td:
            u=Local8(td);u.counts=Counter()
            try:result[str(ms)]=next(iter(measure(u,p,ms)),None)
            finally:u.close()
    for row in result.values():
        if not row or str(row['move']) in tests:continue
        b=row['move'];x={};tests[str(b)]=x
        with tempfile.TemporaryDirectory(dir=HOME63) as td:
            u=Local8(td);u.counts=Counter()
            try:
                d=step(u,p,b)
                if not d:x['state']='ineligible'
                elif d.get('terminal'):x['state']='terminal'
                else:
                    x.update(state='ranked',ws=d['ws'],miss=d['miss'])
                    q=p+bytes([b,d['ws'][0]])
                    if len(q)<=32:x['reply']=next(iter(measure(u,q,900)),None)
            finally:u.close()
    print('PAIR',index,p.hex(),len(tests),flush=True)
    return dict(p=p.hex(),short=budgets[0],rows=result,tests=tests)
def run():
    f=init63()
    db=HOME63/'paired.sqlite'
    if not db.exists():copy_db(SEARCH,db)
    use(f,db);supplements(f)
    rows=read(HOME63/'review-plan.json')['rows']
    with mp.get_context('fork').Pool(4,maxtasksperchild=12) as pool:results=pool.map(compare,enumerate(rows),chunksize=1)
    atomic(HOME63/'paired.json',dict(base=HASH62,profile=ident8(),rows=results))
    print('END MATCH',len(results),flush=True)
if __name__=='__main__':run()
