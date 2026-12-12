"""Compare opening Black candidates against their own frozen eight. Hypothetical moves have a separate, non-certifying rank store."""
from pathlib import Path
import sys,statistics
HOME66=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME66.parent/'solver-v65'/'src'))
from reload65 import *
HASH65='ddfa6e8193ec4eff7acd5d8ea0fe5e464ea7d02af9d706805da437c6e6637e28'
S65=HOME65/'result';EXPERIMENT=HOME66/'open.sqlite'
def live66():return live65() and not (HOME66/'STOP').exists()
def check66():
    guard65()
    require(live66() and read(HOME65/'current.json')==read(HOME65/'sealed-result.json') and read(HOME65/'current.json')['sha256']==HASH65==sha((S65/'delta.json').read_bytes()).hex(),'changed v65')
def init66():
    check66();prefer()
    if not EXPERIMENT.exists():copy_db(OUT65,EXPERIMENT)
    # The locked v65 rank snapshot is sufficient for evaluations. No trial can certify a board.
    raw=(HOME65/'prior-cache.dat').read_bytes()
    require(read(HOME65/'prior-cache.json')==dict(base=HASH64,profile=ident8(),digest=sha(raw).hex()),'bad prior')
    f=Forest.__new__(Forest);f.__dict__.update(Safe(io.BytesIO(raw)).load());repair8.forest=f;repair8.profile=bytes.fromhex(ident8())
    attach65(f,EXPERIMENT);supplements(f)
    return f
def cases():
    rows=[];priority=[]
    for r in read(S65/'pressure.json')['rows']:
        if r['verified']:continue
        p=bytes.fromhex(r['h'])
        for e in read(S65/'edges.json')['open']:
            q=bytes.fromhex(e['path'])
            if len(q)>4 or q[:2]!=p:continue
            row=dict(p=q.hex(),old=e['b'],need=e['need'],order=e['order'])
            if len(q)==2:
                row['pending']=r['pending'];rows.append(row)
            else:
                row['pending']=next(o['pending'] for o in r['white4'] if o['white']==seq(q[-1:]))
                priority.append(row)
    priority.sort(key=lambda x:(-x['pending'],x['p']))
    return rows+priority
def options(r):
    check66();p=bytes.fromhex(r['p']);old=r['old']
    with tempfile.TemporaryDirectory(dir=HOME66) as td:
        u=Local8(td);u.counts=Counter()
        try:
            pin=u.pins.get(board(p));require(pin is None or pin[0]==old,'wrong fixed move')
            valid=[];seen={old};rows=measure(u,p,2800,5)
            choices=[old];listed={}
            for i in range(2):
                for z in rows:
                    b=z['move'];listed.setdefault(b,z)
                    if b not in seen:choices.append(b);seen.add(b)
                if len(choices)>=4:break
                rows=measure(u,p,2300,4,list(seen))
            for b in choices:
                if len(valid)>=4:break
                rr=check_action(u.r,p,b)
                if not rr:continue
                shadow=bool(pin and pin[0]!=b)
                if shadow:
                    # For ranking-only alternatives the score cannot change the approved opening.
                    keep=u.pins;u.pins={k:v for k,v in keep.items() if k!=board(p)}
                    try:ws=u.rank8(p,b)
                    finally:u.pins=keep
                else:ws=u.rank8(p,b)
                if len(ws)!=8:continue
                require(len(set(ws))==8 and set(ws)<=set(rr) and all(V.in_area(v,p+bytes([b])) for v in ws),'missing reply')
                if b==old:require(ws==r['order'],'prior order')
                valid.append(dict(b=b,shadow=shadow,ws=ws,probe=listed.get(b)))
            require(valid and valid[0]['b']==old,'no incumbent')
            print('CANDIDATES',seq(p),'pinned' if pin else 'free',seq([z['b'] for z in valid]),flush=True)
            return dict(**r,pinned=bool(pin),options=valid)
        finally:u.close()
def evaluate(group):
    from contextlib import suppress
    results=[]
    with tempfile.TemporaryDirectory(dir=HOME66) as td:
        u=None
        try:
            for q,ms in group:
                require(live66(),'stop')
                dest=HOME66/'ratings'/('%d-%s.json'%(ms,q.hex()))
                if dest.exists():res=read(dest)
                else:
                    for attempt in range(5):
                        try:
                            if u is None:
                                u=Local8(td);u.counts=Counter()
                            z=next(iter(measure(u,q,ms)),None)
                            if z and z['rate']!=None:break
                        except (RuntimeError,TimeoutError,BrokenPipeError) as exc:
                            print('RETRY',q.hex(),str(exc)[:80],flush=True)
                        if u:
                            with suppress(Exception):u.close()
                        u=None;time.sleep(.2*(1+attempt))
                    else:raise RuntimeError('no evaluation '+q.hex())
                    res=dict(q=q.hex(),value=z)
                    atomic(dest,res)
                require(res['q']==q.hex() and res['value']['ms']==ms,'rating scope')
                results.append((rt(q),res))
        finally:
            if u:
                with suppress(Exception):u.close()
    return results
def order(o):
    return (-o['mean'],-o['floor'],o['length'],o['b'])
def score66(rows,ms,k):
    paths={}
    for r in rows:
        p=bytes.fromhex(r['p'])
        for o in r['options']:
            for v in o['ws']:
                q=p+bytes([o['b'],v]);paths.setdefault(rt(q),q)
    print('MEASURE',ms,len(paths),flush=True)
    jobs=sorted([(q,ms) for q in paths.values()],key=lambda z:sha(z[0]))
    (HOME66/'ratings').mkdir(exist_ok=True)
    jobs=[jobs[i:i+5] for i in range(0,len(jobs),5)]
    with mp.get_context('fork').Pool(k,maxtasksperchild=10) as pool:
        results={}
        for block in pool.imap_unordered(evaluate,jobs,chunksize=1):
            results.update(block)
            if len(results)%100==0:print('SCORED',ms,len(results),flush=True)
    for r in rows:
        p=bytes.fromhex(r['p'])
        for o in r['options']:
            after=[results[rt(p+bytes([o['b'],v]))] for v in o['ws']]
            require(all(z['value'] and z['value']['rate']!=None for z in after),'incomplete scores')
            rates=[z['value']['rate'] for z in after]
            o.update(after=after,mean=sum(rates)/8,floor=min(rates),length=sum(score(z['value']) for z in after)/8)
        r['options'].sort(key=order)
        best=next(o for o in r['options'] if not o['shadow']);base=next(o for o in r['options'] if o['b']==r['old'])
        r.update(best=best['b'],gain=best['mean']-base['mean'])
        print('BEST',ms,seq(p),seq([r['old']]),seq([best['b']]),round(best['mean'],4),round(best['floor'],4),round(r['gain'],4),flush=True)
    return dict(base=HASH65,profile=ident8(),ms=ms,unique=len(paths),rows=rows)
def run():
    f=init66();lst=cases();atomic(HOME66/'list.json',lst)
    if (HOME66/'choices.json').exists():group=read(HOME66/'choices.json')
    else:
        with mp.get_context('fork').Pool(10) as pool:group=pool.map(options,lst[:17],chunksize=1)
    atomic(HOME66/'choices.json',group)
    initial=score66(group,800,12)
    atomic(HOME66/'initial.json',initial)
    finalists=[]
    for r in group:
        top={o['b'] for o in r['options'][:2]}|{r['old'],r['best']}
        finalists.append(dict(r,options=[dict(o) for o in r['options'] if o['b'] in top]))
    final=score66(finalists,2100,12);check66();atomic(HOME66/'final.json',final)
    print('END OPEN',len(lst),len(group),flush=True)
if __name__=='__main__':run()

