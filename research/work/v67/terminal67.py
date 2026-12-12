"""Full 4-by-8 comparisons at the bottleneck. The reference is always included."""
from snapshot67 import *
refs=['70616281716f5380828b725299','70616281716f5380828b72','70616281716f538082','7040802462324e','7040801390a072']
def start():
    guard();f=init66();require(DB67.is_file(),'need original rating store')
    attach65(f,DB67);supplements(f);return f
def candidates(h):
    a=bytes.fromhex(h);p=a[:-1];old=a[-1]
    for _ in range(4):
        try:
            with engine() as u:
                require(reachable8(p,u.r,u.pins),'bad parent')
                for j in range(2,len(p),2):require(p[j+1] in u.rank8(p[:j],p[j]),'unfrozen parent')
                vals={};seen=set()
                for j in range(3):
                    rows=measure(u,p,3100,5,list(seen))
                    for b in ([old] if not j else [])+[r['move'] for r in rows]:
                        if b in seen:continue
                        seen.add(b);d=step(u,p,b)
                        if d and not d.get('terminal'):
                            vals[b]=dict(b=b,ws=d['ws'],shadow=False)
                        if len(vals)>=4:break
                    if len(vals)>=4:break
                require(len(vals)==4 and old in vals,'no legal comparison')
                return dict(p=p.hex(),old=old,options=list(vals.values()))
        except (RuntimeError,TimeoutError,BrokenPipeError) as e:print('REOPEN',h,str(e)[:60],flush=True)
    raise RuntimeError('failed candidates '+h)
def scoregroup(group):
    out=[]
    for q in group:
        guard()
        dst=D67/'values'/('%s.json'%q.hex())
        if not dst.exists():
            for i in range(5):
                try:
                    with engine() as u:
                        k=(1,2,3,1,2)[i]
                        x=next(iter(measure(u,q,2100,k)),None)
                        if x and x['rate'] is None:
                            t=u.direct(q)
                            if t and t[0]=='v' and tuple(t[1])==(x['move'],) and check_action(u.r,q,x['move'])==[]:
                                c=u.issue(q,t)
                                x.update(raw=x['eval'],eval='+M1',rate=1.0,source='referee-win',certificate=c)
                                print('TERMINAL',q.hex(),x['move'],flush=True)
                        if not x or x['rate'] is None:
                            print('EMPTY',q.hex(),k,x,tactic.inspect(q),flush=True);continue
                        x['multiPV']=k
                    atomic(dst,dict(q=q.hex(),value=x));break
                except (RuntimeError,TimeoutError,BrokenPipeError) as e:print('retry',str(e)[:60],flush=True)
        if dst.exists():out.append((rt(q),read(dst)))
    return out
def study():
    for _ in range(220):
        guard()
        if 'MISSING' in (D67/'pivottest67.log').read_text() or (D67/'pivot.json').exists():break
        time.sleep(1)
    else:raise RuntimeError('pending measurements')
    start()
    req=D67/'candidates.json'
    if not req.exists():
        with mp.get_context('fork').Pool(5) as pool:atomic(req,pool.map(candidates,refs))
    rows=read(req);paths={}
    for r in rows:
        p=bytes.fromhex(r['p'])
        for o in r['options']:
            for v in o['ws']:
                q=p+bytes([o['b'],v]);paths.setdefault(rt(q),q)
    print('TESTS',len(paths),flush=True);answers={}
    (D67/'values').mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(10) as pool:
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
    guard();atomic(D67/'pivot.json',dict(base=HASH65,ms=2100,criterion='maximin',unique=len(answers),rows=rows))
if __name__=='__main__':study()


