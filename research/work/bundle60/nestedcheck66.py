"""Verify the two nested v66 samples offline. Engine scores alone do not certify a line."""
import argparse
import json
from pathlib import Path
from opening66 import ROOT,BASE,PROFILE,read,cases,point,require
try:
    from auditmax66 import audit,evaluate,ranked
except ModuleNotFoundError:
    from maximin66 import audit,evaluate,ranked


def branches(folder,baseline):
    table=read(folder/'maximin.json')
    field=read(folder/'choices.json')+read(folder/'remaining-choices.json')
    audit(table,baseline,read(folder/'pins.json'),field,{})
    roots=[r for r in table['rows'] if len(r['p'])==4]
    best=min((r for r in roots if not r['pinned']),key=lambda r:ranked(r['options'][0]))
    shadows=[r for r in roots if r['options'][0]['shadow']]
    require(len(roots)==7 and len(shadows)==1,'unexpected parent selection')
    result=[]
    for r in [best]+shadows:
        o=r['options'][0]
        a=bytes.fromhex(r['p'])+bytes([o['b']])
        result.append(dict(a=a.hex(),shadow=o['shadow'],ws=o['ws'],floor=o['floor']))
    return result


def verify(doc,source,parents):
    require(doc['base']==BASE and doc['profile']==PROFILE and doc['criterion']=='maximin' and
            doc['ms']==2100 and len(doc['parents'])==len(parents)==2 and
            len(doc['rows'])==len(source)==16,'wrong sample scope')
    first={};seen={};out=[]
    for j,(parent,reported) in enumerate(zip(parents,doc['parents'])):
        require(reported['shadow'] is parent['shadow'] and
                all(reported[k]==v for k,v in parent.items()),'altered parent')
        sub=[]
        for i,w in enumerate(parent['ws']):
            idx=8*j+i;src=source[idx];row=doc['rows'][idx]
            p=bytes.fromhex(parent['a'])+bytes([w]);seed=src['options'][0]['b']
            require(src['p']==row['p']==p.hex() and src['pinned'] is row['pinned'] is False and
                    src['old']==row['old']==seed and src['pending']==row['pending']==8,
                    'incorrect White 4 or engine first choice '+p.hex())
            target={o['b']:o for o in row['options']}
            require(len(src['options'])==len(row['options'])==len(target)==4 and
                    {o['b'] for o in src['options']}==set(target),'candidate set '+p.hex())
            candidates=[]
            for o in src['options']:
                require(o['probe'] and o['probe']['ms']==2800 and o['shadow'] is False,
                        'missing probe or unexpected child lock')
                candidates.append(evaluate(target[o['b']],o,p,first,seen))
            initial=candidates[0]
            candidates.sort(key=ranked);best=candidates[0]
            require([o['b'] for o in candidates]==list(target) and row['best']==best['b'] and
                    abs(best['floor']-initial['floor']-row['gain'])<1e-12 and
                    abs(best['mean']-initial['mean']-row['meanGain'])<1e-12,
                    'incorrect winner or deltas '+p.hex())
            sub.append(dict(rank=i+1,white4=point(w),seed=point(seed),black5=point(best['b']),
                            worst6=best['worst'],floor=best['floor'],mean=best['mean'],
                            seedFloor=initial['floor'],b=best['b']))
        floors=[x['floor'] for x in sub];bound=min(floors)
        require(reported['floors']==floors and reported['bound']==bound and
                reported['b5']==[x['b'] for x in sub],'incorrect three-ply backup')
        out.append(dict(path=' '.join(map(point,bytes.fromhex(parent['a']))),shadow=parent['shadow'],
                        direct=parent['floor'],bound=bound,seedBound=min(x['seedFloor'] for x in sub),
                        changed=sum(x['seed']!=x['black5'] for x in sub),
                        improved=sum(x['seedFloor']<x['floor'] for x in sub),
                        worst4=[(x['rank'],x['white4']) for x in sub if x['floor']==bound],rows=sub))
    require(doc['unique']==len(seen)==len(first),'incorrect transposition count')
    return out


def check(root=ROOT,details=False):
    folder=root/'v66';base=cases(root)
    require(base==read(folder/'list.json'),'changed baseline')
    doc=read(folder/'nested.json')
    results=verify(doc,read(folder/'nested-choices.json'),branches(folder,base))
    print('verified 2 branches, 16 White 4 moves, 64 Black 5 candidates, 512 ratings, unique',doc['unique'])
    for r in results:
        print(r['path'],'shadow' if r['shadow'] else 'eligible','direct',round(r['direct'],7),
              'seed bound',round(r['seedBound'],7),'backed-up',round(r['bound'],7),
              'worst White 4',r['worst4'],'changed',r['changed'],'improved',r['improved'])
        for z in r['rows']:
            print(z['rank'],z['white4'],z['seed'],'->',z['black5'],round(z['floor'],7),'worst White 6',z['worst6'])
    if details:print(json.dumps(results,indent=2))
    return results

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,default=ROOT)
    parser.add_argument('--details',action='store_true')
    args=parser.parse_args()
    check(args.bundle,args.details)
