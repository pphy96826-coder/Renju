"""Offline audit of v66's full 4-by-8 maximin sample. Uses only opening66.py and saved JSON."""
import argparse
import json
from pathlib import Path
from opening66 import ROOT, BASE, PROFILE, read, cases, point, near, key, score, phase, require

PINS={'7061':98,'7060':126,'70607e62':125}

def ranked(o):
    return -o['floor'],-o['mean'],o['length'],o['b']

def by_mean(o):
    return -o['mean'],-o['floor'],o['length'],o['b']

def evaluate(record, expected, p, first, seen):
    b=expected['b'];ws=expected['ws'];a=p+bytes([b])
    require(all(record[k]==expected[k] for k in ('b','probe','shadow','ws')) and
            len(record['after'])==len(ws)==8 and 0<=b<225 and near(b,p) and
            all(0<=w<225 and near(w,a) for w in ws) and len(set(a)|set(ws))==len(a)+8,
            'incorrect candidate/replies '+p.hex())
    probe=expected['probe']
    if probe:
        require(probe['move']==b and probe['ms'] in (2300,2800),'probe mismatch')
        score(probe,p,probe['ms'])
    rates=[];lengths=[]
    for w,z in zip(ws,record['after']):
        q=a+bytes([w]);k=key(q)
        require(z['q']==first.setdefault(k,q.hex()) and seen.setdefault(k,z)==z,
                'incorrect transposition '+q.hex())
        r,l=score(z['value'],q,2100);rates.append(r);lengths.append(l)
    out=dict(b=b,mean=sum(rates)/8,floor=min(rates),length=sum(lengths)/8)
    require(all(abs(record[k]-out[k])<1e-12 for k in ('floor','mean','length')),
            'aggregate mismatch '+p.hex())
    out['worst']=[(i,point(w)) for i,(w,r) in enumerate(zip(ws,rates),1) if r==out['floor']]
    return out

def audit(doc,lst,pins,field,previous):
    first={};seen={};results=[]
    require(doc['base']==BASE and doc['profile']==PROFILE and doc['criterion']=='maximin' and
            doc['ms']==2100 and len(lst)==len(field)==len(doc['rows'])==42,'wrong scope or budget')
    require(pins=={c['p']:PINS.get(c['p']) for c in lst} and set(PINS)<=set(pins),'pin scope')
    for orig,src,row in zip(lst,field,doc['rows']):
        h=orig['p'];p=bytes.fromhex(h);pin=pins[h];old=orig['old']
        require(all(row[k]==src[k]==v for k,v in orig.items()) and
                row['pinned'] is src['pinned'] is (pin is not None) and pin in (None,old),
                'route changed '+h)
        opts=src['options'];actual={o['b']:o for o in row['options']}
        require(len(actual)==len(row['options'])==len(opts)==4 and set(actual)=={o['b'] for o in opts}
                and opts[0]['b']==old and opts[0]['ws']==orig['order'],'missing option '+h)
        tested={}
        for o in opts:
            b=o['b']
            require(o['shadow'] is (pin is not None and b!=pin),'pin bypass '+h)
            tested[b]=evaluate(actual[b],o,p,first,seen)
        order=sorted(tested.values(),key=ranked)
        require([o['b'] for o in order]==list(actual),'incorrect maximin order '+h)
        allowed=[o for o in order if pin in (None,o['b'])]
        top=allowed[0];cur=tested[old];avg=min(allowed,key=by_mean)
        gain=top['floor']-cur['floor'];mg=top['mean']-cur['mean']
        require(row['best']==top['b'] and gain>=0 and abs(gain-row['gain'])<1e-12 and
                abs(mg-row['meanGain'])<1e-12,'wrong winner or improvement '+h)
        short=tested[previous[h]] if h in previous else None
        results.append(dict(path=' '.join(map(point,p)),pinned=pin is not None,
            old=point(old),best=point(top['b']),floor=top['floor'],mean=top['mean'],worst=top['worst'],
            gain=gain,meanGain=mg,meanWinner=point(avg['b']),vsMean=top['floor']-avg['floor'],
            previous=point(short['b']) if short else None,vsPrevious=top['floor']-short['floor'] if short else None,
            unrestricted=point(order[0]['b']),shadowGain=order[0]['floor']-top['floor'],
            candidates=[dict(o,b=point(o['b'])) for o in order]))
    require(len(seen)==len(first)==doc['unique'],'wrong unique count')
    return results,seen

def check(root=ROOT,details=False):
    folder=root/'v66';lst=cases(root)
    require(read(folder/'list.json')==lst,'stale v65 routes')
    field=[];previous={};old_entries={}
    for prefix in ('','remaining-'):
        group=read(folder/(prefix+'choices.json'));field.extend(group)
        f=folder/(prefix+'final.json')
        if f.exists():
            initial=phase(folder/(prefix+'initial.json'),group,800)
            for r in phase(f,initial,2100):
                previous[r['p']]=r['best']
                for o in r['options']:
                    for entry in o['after']:old_entries[entry['q']]=entry
    results,seen=audit(read(folder/'maximin.json'),lst,read(folder/'pins.json'),field,previous)
    cached=[z for z in seen.values() if z['q'] in old_entries]
    print('maximin positions',len(results),'options',len(results)*4,'scores',len(results)*32,
          'unique',len(seen),'same paths as prior 2100ms',len(cached),
          'identical records',sum(z==old_entries[z['q']] for z in cached))
    for field,delta in [('old','gain'),('meanWinner','vsMean'),('previous','vsPrevious')]:
        scope=[r for r in results if r[field] is not None];diff=[r for r in scope if r[field]!=r['best']]
        print('vs',field,'positions',len(scope),'changed',len(diff),
              'floor improved',sum(r[delta]>0 for r in diff),'tied',sum(r[delta]==0 for r in diff),
              'mean floor gain in points',round(100*sum(r[delta] for r in scope)/len(scope),5) if scope else None)
    for r in results:
        if r['pinned'] or r['best']!=r['meanWinner']:
            print(r['path'],'old',r['old'],'by mean',r['meanWinner'],'maximin',r['best'],
                  'floor',round(r['floor'],6),'worst',r['worst'],'pinned',r['pinned'],
                  'unrestricted',r['unrestricted'],'shadow gain',round(r['shadowGain'],6))
    if details:print(json.dumps(results,indent=2))
    return results

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,default=ROOT)
    parser.add_argument('--details',action='store_true')
    args=parser.parse_args()
    check(args.bundle,args.details)
