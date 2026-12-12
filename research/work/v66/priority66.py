"""Try the best admissible openings first. Proof attempts never use a score as an AND certificate."""
from open66 import *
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
    first=[]
    for rs in [third,fifth]:
        if rs:first.append(rs[0])
    for rs in [fifth,third]:
        first+= [r for r in rs if r['best']!=r['old'] and r not in first][:4]
    first+=sorted([r for r in group if r not in first and not r['pinned'] and r['gain']>0],key=lambda r:(-r['gain'],key(r)))[:2]
    return first
def attempt66(f,rows,name,workers,sec):
    folder=HOME66/name
    if not folder.exists():folder.mkdir()
    with tempfile.TemporaryDirectory(dir=HOME66) as td:
        u=Local8(td);u.counts=Counter()
        try:
            trials=[];tasks={}
            for r in choose(rows):
                p=bytes.fromhex(r['p']);b=r['best'];x=next(v for v in r['options'] if v['b']==b)
                require(not x['shadow'] and not any(o['mean']>x['mean'] for o in r['options'] if not o['shadow']),'ranking')
                d=step(u,p,b);require(d and not d.get('terminal') and d['ws']==x['ws'],'wrong order')
                job=dict(p=r['p'],old=r['old'],b=b,mean=x['mean'],floor=x['floor'],gain=r['gain'],ws=x['ws'],missing=d['miss'])
                trials.append(job)
                for w in sorted(d['miss'],key=lambda w:x['after'][x['ws'].index(w)]['value']['rate']):
                    q=p+bytes([b,w]);tasks.setdefault(rt(q),q)
                print('FIRST',seq(p),seq([b]),x['mean'],seq(d['miss']),flush=True)
            atomic(folder/'selected.json',dict(base=HASH65,rows=trials))
            dest=folder/'children'
            if tasks and not (dest/'summary.json').exists():
                solve50.Adaptive=EarlyBlack;work(f,str(dest),list(tasks.values()),{},sec,1200,workers)
            supplements(f)
            if tasks:
                for doc in pack(str(dest)):
                    if not doc['closed']:continue
                    c,=doc['proofs'];g=c['graph'];q=bytes(g['path']);reg=required(V,g)
                    require(q.hex()==doc['path'] and validate8(g,reg,repair8.profile,35).hex()==c['digest'],'claim')
                    require(all(f.rank.get((q[:2].hex(),bytes.fromhex(h)),[])[:8]==ws for h,ws in reg.items()),'scope')
                    f.trees[rt(q)]=V.from_json(g)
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
    full='full' in sys.argv
    files=['final.json']+(['remaining-final.json'] if full else [])
    for _ in range(300):
        if all((HOME66/n).exists() for n in files):break
        check66();time.sleep(2)
    else:raise RuntimeError('waiting for final scores')
    rows=sum([read(HOME66/n)['rows'] for n in files],[])
    supplements(f)
    attempt66(f,rows,'overall' if full else 'leaders',8 if full else 5,18 if full else 12)
if __name__=='__main__':run()

