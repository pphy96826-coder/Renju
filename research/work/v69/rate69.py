"""Score alternative continuations against every frozen White response. No trial writes to the published index."""
from pathlib import Path
import sys
D69=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D69.parent/'solver-v68'/'src'))
from session68 import *
BASE68='5b3f6684eebc38ca74a49c892b3e99d6b80ce5f28dc49f3f599a5283d88c7bda'
DB69=D69/'ranks.sqlite'
def live69():return live68() and not (D69/'STOP').exists()
def safe69():
    check68()
    require(live69() and sha((D68/'session.json').read_bytes()).hex()==BASE68 and
            sha((D68/'verified.json').read_bytes()).hex()=='6712a65e9f7e61d572c655676cc6238f73152904aadfa87ac7c4802e4c1175e1' and
            sha((D68/'coverage.json').read_bytes()).hex()=='5fae6e976d8a6dd930188cd777c2aaf02914783beb5ad9537dc678927b6b0ad9','study changed')
def base69():
    safe69();f=init66()
    if not DB69.exists():
        temp=D69/'copy.db'
        copy_db(DB68,temp);temp.replace(DB69)
    attach65(f,DB69);supplements(f);solve50.safe=live69;seal51.live=live69
    return f
def focus():
    s=read(D68/'session.json')['history'][-1]
    targets={}
    for a in s['selected']:
        z=next(x for x in s['choices'] if x['a']==a)
        for v in z['left']:
            q=bytes.fromhex(a)+bytes([v])
            x=next(t for r,o,p,t in rows67() if q==p)
            targets[q.hex()]=x['move']
    require(len(targets)==7,'target drift')
    return targets
@contextmanager
def local():
    with tempfile.TemporaryDirectory(dir=D69) as td:
        u=Local8(td);u.counts=Counter()
        try:yield u
        finally:u.close()
def candidates(h):
    a=bytes.fromhex(h);p=a[:-1];old=a[-1]
    for _ in range(4):
        try:
            with local() as u:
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
        safe69()
        dst=D69/'values'/('%s.json'%q.hex())
        if not dst.exists():
            for i in range(5):
                try:
                    with local() as u:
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
    base69()
    refs=[h+bytes([b]).hex() for h,b in focus().items()]
    print('TARGETS',refs,flush=True)
    req=D69/'candidates.json'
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
    safe69();atomic(D69/'pivot.json',dict(base=HASH67,session=BASE68,ms=2100,criterion='maximin',unique=len(answers),rows=rows))
if __name__=='__main__':study()



