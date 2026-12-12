"""Every legal candidate receives its own eight White replies at a matched budget. Use maximin, with mean as the first tie break."""
from open66 import *
def order(o):
    return (-o['floor'],-o['mean'],o['length'],o['b'])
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
        r.update(best=best['b'],gain=best['floor']-base['floor'],meanGain=best['mean']-base['mean'])
        print('BEST',ms,seq(p),seq([r['old']]),seq([best['b']]),round(best['mean'],4),round(best['floor'],4),round(r['gain'],4),flush=True)
    return dict(base=HASH65,profile=ident8(),criterion='maximin',ms=ms,unique=len(paths),rows=rows)

def run():
    init66();lst=cases()
    group=read(HOME66/'choices.json')+read(HOME66/'remaining-choices.json')
    require(len(lst)==42 and all(len(r['options'])==4 and len(set(o['b'] for o in r['options']))==4 and all(len(set(o['ws']))==8==len(o['ws']) for o in r['options']) for r in group),'incomplete field')
    require([{k:r[k] for k in lst[0]} for r in group]==lst,'wrong set')
    final=score66(group,2100,12);check66();atomic(HOME66/'maximin.json',final)
    print('END MAXIMIN',len(group),flush=True)
if __name__=='__main__':run()
