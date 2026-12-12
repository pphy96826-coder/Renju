"""Scout the restricted replies to forcing Black 5 plans on each opening. Preserve every exact child."""
from base53 import *
from pilot50 import options,step
from collections import defaultdict
from layers50 import attach
from and50 import Waves
def targets():
    groups={};prior=read(S52/'pressure.json')['rows']
    for r in prior:
        for x in r['white4']:
            if x['pending']>=6 and not x['solved']:
                p=moves(' '.join(['H8',r['white'],r['black'],x['white']]))
                groups[p]=x
    choices=[];qs={}
    for d in read(U/'ranked4.json'):
        a=bytes.fromhex(d['prefix']);p=a[:4]
        if p not in groups or len(d['miss'])!=2 or co(a[4])==groups[p]['black']:continue
        if min(d['score'])>30 and max(d['score'])>500:continue
        if max(d['score'])>=500:continue
        choices.append(d)
        for w in d['miss']:
            q=a+bytes([w]);qs.setdefault(rt(q),q)
    return choices,list(qs.values())
def initial(f):
    prefix=HOME53/'wing-probes.json';choices,qs=targets()
    if not prefix.exists():
        with mp.get_context('fork').Pool(10,maxtasksperchild=6) as pool:
            items=list(pool.imap(options,[(q,None,4250) for q in qs],chunksize=1))
        atomic(prefix,dict(profile=ident8(),base=HASH52,choices=choices,items=items))
    samples=read(prefix)
    require(samples['base']==HASH52 and samples['choices']==choices,'plan')
    supplements(f)
    opts={rt(bytes.fromhex(x['p'])):x['options'] for x in samples['items']}
    best=[]
    for d in choices:
        a=bytes.fromhex(d['prefix']);moveset=[]
        for w in d['miss']:
            q=a+bytes([w]);items=opts[rt(q)]
            top=min(((z['estimate'],len(z['miss']),co(z['b'])) for z in items),default=(999,99,'-'))
            moveset.append(top)
        worst=max(x[0] for x in moveset)
        price=(worst>29,worst>=500,sum(d[0]>29 for d in moveset),sum(min(d[0],48) for d in moveset)+sum(d[1] for d in moveset)*.45,worst)
        best.append((price,a,moveset))
    for price,a,rows in sorted(best):print('PLAN',seq(a),[(x[2],round(x[0],3),x[1]) for x in rows],flush=True)
    return best,opts
def pairs_for(paths,opts):
    selected=[]
    for key in paths:
        a=moves(key)
        d=next(x for x in read(U/'ranked4.json') if x['prefix']==a.hex())
        for w in d['miss']:
            q=a+bytes([w]);selected.append((q,opts[rt(q)]))
    return selected
def run(f,slug,pairs,rounds=10,workers=10):
    labels=[];base=name53(slug)
    for i in range(rounds+1):
        guard53();d=stage(f,pairs,labels,base+'-stage'+str(i))
        require(d['labels']==labels and d['profile']==ident8(),'history')
        atomic(HOME53/(slug+'.json'),dict(profile=ident8(),base=HASH52,stage=slug+'-stage'+str(i),labels=labels))
        if not d['todo'] or i==rounds:break
        sec,ms,cap=[(11,1650,72),(13,2250,86),(13,2300,82),(14,2600,80),(15,3000,80),(16,3400,68),(17,3800,57),(19,4200,45),(21,4700,42),(23,5100,40)][min(i,9)]
        jobs=schedule(d,labels,sec,ms,cap)
        if not jobs:break
        name=slug+'-work'+str(i)
        batch(f,name,jobs,sec,ms,workers);labels.append(name53(name))
    print('END',slug,i,d['left'],flush=True)
if __name__=='__main__':
    f=warm53();best,opts=initial(f)
    if len(sys.argv)>1:run(f,sys.argv[1],pairs_for([x.replace('_',' ') for x in sys.argv[2:]],opts))

