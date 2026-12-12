"""Strict full-white completion: first generate short continuations, plus ranked rollbacks."""
from stage79 import fetch
from library79 import DATA,unresolved,key,pt,name,tr
from cohort78 import *
V80=DATA/'plan80'
BASE=DATA/'checked79'
P=V80
def save(n,d):dump(P/(n+'.json.gz'),d)
def take(n):return read(P/(n+'.json.gz'))
def targets():
    d=unresolved(BASE)
    g={quickcanon(q)[0]:q for q in d}
    return d,g
def go():
    start=time.monotonic();P.mkdir(exist_ok=True)
    d,roots=targets()
    rk=fetch('ranks')
    qs={quickcanon(q)[0]:q for a in d.values()for q in a}
    vs={key(bytes.fromhex(h)):v for h,v in rk.items()}
    for q in qs.values():
        if key(q)in vs:rk[q.hex()]=vs[key(q)]
    print('BEGIN',len(d),len(roots),len(qs),flush=True)
    def elapsed():return round(time.monotonic()-start,1)
    with mp.get_context('fork').Pool(24)as evaluate,mp.get_context('fork').Pool(94)as pp:
        jobs=[(q,7,1600,240000)for q in list(roots.values())+list(qs.values())if q.hex()not in rk]
        rk.update(evaluate.imap_unordered(start_worker,jobs))
        save('r0',rk)
        print('RATED',len(jobs),Counter(name(grades(rk,q)[0])if grades(rk,q)else '-' for q in roots.values()),elapsed(),flush=True)
        actions={}; cache={}
        for h,z in fetch('probes').items():
            a=bytes.fromhex(h)
            if quickcanon(a[:-1])[0] in roots:cache[quickcanon(a)[0]]=a,z
        for q in list(roots.values())+list(qs.values()):
            pr=grades(rk,q)[:6 if len(q)==4 else 4]
            if len(q)==4:pr+=list(map(pt,'G9 J6 F10 K5 G7 I9 H7 I8'.split()))
            elif value(rk,q)<0:continue
            for b in dict.fromkeys(pr):
                if b in q:continue
                a=q+bytes([b]);k=quickcanon(a)[0]
                if k not in cache:actions[k]=a
        print('READY',len(cache),len(actions),elapsed(),flush=True)
        result={a.hex():z for a,z in cache.values()}
        for a,z in pp.imap_unordered(probe,actions.values()):result[a.hex()]=z
        save('p0',result)
        print('PROBED',len(result),Counter((len(h)//2,z['misses'] if z else -1)for h,z in result.items()).most_common(24),elapsed(),flush=True)
        want={}
        for h,z in result.items():
            if not z or z['misses']>7:continue
            for w,t in z['exceptions']:
                if t:continue
                q=bytes.fromhex(h)+bytes([w]);k=quickcanon(q)[0]
                if k not in qs:want[k]=q
        print('NEED',len(want),elapsed(),flush=True)
        weakwins=list(pp.imap_unordered(weak,want.values(),chunksize=2));save('w0',weakwins)
        failed={bytes.fromhex(h)for h,t,c in weakwins if not t}
        print('WEAK',len(weakwins)-len(failed),len(failed),elapsed(),flush=True)
        rr=dict(evaluate.imap_unordered(start_worker,[(q,4,850,110000)for q in failed]));save('r1',rr)
        todo=[(q,grades(rr,q)[0]if grades(rr,q)else -1,25,9,1350000,3) for q in failed if value(rr,q)>50]
        strong=[(h,t,0)for h,t,r in pp.imap_unordered(search,todo)if t]
        save('s0',strong)
        print('HARD',len(todo),len(strong),elapsed(),flush=True)
        evaluate.close();evaluate.join()
if __name__=='__main__':go()
