"""Full evaluations at internal bottlenecks, including the current action."""
from rate69 import *
def study():
    base69()
    refs=["704080427e3e7f7d618e62413f8c0f","704080327e1624147f7d15","704080427e3e7f7d61","7040802290a0725e71314f6f8e13049c01","7040802290a0725e71314f6f8e","7040802290608e4f5e133120a0b072","7040802290a072314f0413338e","704080427e4341736254817f338363"]
    print('TARGETS',refs,flush=True)
    req=D69/'deep-candidates.json'
    if not req.exists():
        with mp.get_context('fork').Pool(5) as pool:atomic(req,pool.map(candidates,refs))
    rows=read(req);paths={}
    for r in rows:
        p=bytes.fromhex(r['p'])
        for o in r['options']:
            for v in o['ws']:
                q=p+bytes([o['b'],v]);paths.setdefault(rt(q),q)
    print('TESTS',len(paths),flush=True);answers={}
    (D69/'values').mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(12) as pool:
        for part in pool.imap_unordered(scoregroup,[[q] for q in paths.values()]):
            answers.update(part)
            if len(answers)%32==0:print('MEASURED',len(answers),flush=True)
    if len(answers)!=len(paths):
        print('MISSING',[q.hex() for k,q in paths.items() if k not in answers],flush=True)
        return
    for r in rows:
        p=bytes.fromhex(r['p'])
        for o in r['options']:
            after=[answers[rt(p+bytes([o['b'],v]))] for v in o['ws']]
            rates=[z['value']['rate'] for z in after]
            require(len(set(o['ws']))==len(rates)==8 and all(z['value']['ms']==2100 for z in after),'missing scores')
            o.update(after=after,mean=sum(rates)/8,floor=min(rates),length=sum(score(z['value']) for z in after)/8)
        r['options'].sort(key=order);r['best']=r['options'][0]['b']
        print('PIVOT',seq(p),'base',co(r['old']),[(co(z['b']),round(z['floor'],4),round(z['mean'],4)) for z in r['options']],flush=True)
    safe69();atomic(D69/'deep-pivot.json',dict(base=HASH67,session=BASE68,ms=2100,criterion='maximin',unique=len(answers),rows=rows))
if __name__=='__main__':study()




