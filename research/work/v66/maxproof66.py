"""Try the best admissible openings first. Proof attempts never use a score as an AND certificate."""
from maximin66 import *
from live64 import EarlyBlack
from collections import Counter
import os
def actual66():
    check66()
    f=init66()
    f.propagate()
    require(len(f.ready)==39813 and len(f.frontier())==111 and len(f.bypassed)==1,'v64 cache')
    apply(f,[str(HOME65/'joint-issued')])
    require(cover_actual(f)==read(S65/'coverage.json') and obligations(f)==read(S65/'edges.json')['open'] and [q.hex() for q in f.frontier()]==read(S65/'frontier.json')['paths'],'base changed')
    require(len(f.frontier())==109 and len(f.ready)==39813,'expected v65')
    fast55.history={}
    solve50.safe=live66
    return f
def choose(group):
    def key(r):
        return (*order(next(o for o in r['options'] if o['b']==r['best']))[:3],-r['gain'],-r['pending'],r['p'])
    third=sorted([r for r in group if len(r['p'])==4],key=key)
    fifth=sorted([r for r in group if len(r['p'])==8],key=key)
    # Each lane takes the strongest minimum first. The incumbent competes in every row.
    first=third[:2]+fifth[:6]
    for rs in [third,fifth]:
        first += [r for r in rs if r['best']!=r['old'] and r not in first][:2]
    return sorted(first,key=key)
def validated(f,folder):
    cnt=0
    for doc in pack(str(folder)):
        if not doc['closed']:continue
        c,=doc['proofs'];g=c['graph'];q=bytes(g['path']);reg=required(V,g)
        require(q.hex()==doc['path'] and validate8(g,reg,repair8.profile,35).hex()==c['digest'],'claim')
        require(all(f.rank.get((q[:2].hex(),bytes.fromhex(h)),[])[:8]==ws for h,ws in reg.items()),'scope')
        f.trees.setdefault(rt(q),V.from_json(g));cnt+=1
    print('VERIFIED',folder,cnt,flush=True)
def attempt66(f,rows,name,workers,sec,take_all=False):
    folder=HOME66/name
    if not folder.exists():folder.mkdir()
    with tempfile.TemporaryDirectory(dir=HOME66) as td:
        u=Local8(td);u.counts=Counter()
        try:
            trials=[];tasks={}
            for r in (rows if take_all else choose(rows)):
                p=bytes.fromhex(r['p']);b=r['best'];x=next(v for v in r['options'] if v['b']==b)
                require(not x['shadow'] and x==min((o for o in r["options"] if not o["shadow"]),key=order) and len(x["after"])==len(set(x["ws"]))==8 and x["floor"]==min(y["value"]["rate"] for y in x["after"]),'ranking')
                d=step(u,p,b);require(d and not d.get('terminal') and d['ws']==x['ws'],'wrong order')
                job=dict(p=r['p'],old=r['old'],b=b,mean=x['mean'],floor=x['floor'],gain=r['gain'],ws=x['ws'],missing=d['miss'])
                trials.append(job)
                for w in sorted(d['miss'],key=lambda w:x['after'][x['ws'].index(w)]['value']['rate']):
                    q=p+bytes([b,w]);tasks.setdefault(rt(q),q)
                print('FIRST',seq(p),seq([b]),x['floor'],seq(d['miss']),flush=True)
            atomic(folder/'selected.json',dict(base=HASH65,rows=trials))
            dest=folder/'children'
            if tasks and not (dest/'summary.json').exists():
                solve50.Adaptive=EarlyBlack;work(f,str(dest),list(tasks.values()),{},sec,1200,workers)
            supplements(f)
            if tasks:
                validated(f,dest)
            out=[]
            for job in trials:
                p=bytes.fromhex(job['p']);b=job['b'];a=p+bytes([b]);d=step(u,p,b);ws=d['ws']
                require(ws==job['ws'] and set(d['miss'])<=set(job['missing']),'stale')
                claim=None
                if not d['miss']:
                    t=('g',b,tuple(ws),{v:u.lookup(a+bytes([v])) for v in ws})
                    require(all(t[3].values()),'incomplete')
                    claim=u.issue(p,t)
                out.append(dict(**job,left=d['miss'],claim=claim))
                print('CHECKED',seq(a),len(d['miss']),claim and claim['nodes'],flush=True)
                atomic(folder/'tested.json',dict(base=HASH65,rows=out))
            print('END PRIORITY',name,len(out),flush=True)
        finally:u.close()
def run():
    f=actual66()
    target=HOME66/'maximin.json'
    for _ in range(260):
        if target.exists():break
        check66();time.sleep(2)
    else:raise RuntimeError('missing scored openings')
    table=read(target)
    require(table['base']==HASH65 and table['profile']==ident8() and table['ms']==2100 and table['criterion']=='maximin' and len(table['rows'])==42,'bad table')
    supplements(f)
    validated(f,HOME66/'leaders'/'children')
    attempt66(f,table['rows'],'maxproof',12,18)
    check66()
if __name__=='__main__':run()

