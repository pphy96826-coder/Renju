"""Build optional White-fourth alternatives without searching a single node.
Prior trial cost and depth guide order only. An opening choice is never a proof.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from collections import defaultdict
import csv,json,argparse
from defense import need,parsed,encode,atomic,point

def pressure(rows,factor=.5):
    """Forecast relative search work for scheduling. Larger groups start first."""
    current,prior=rows
    need(current.keys()==prior.keys()and all(x>0 for x in prior.values()),'incomparable histories')
    growth=sum(current.values())/sum(prior.values())
    return {k:v*(v/prior[k])**factor*growth**(1-factor) for k,v in current.items()}

def load_plan(path):
    d={}
    if not path:return d
    for r in map(json.loads,Path(path).read_text().splitlines()):
        q=parsed(r['head']);moves=tuple(point(p)for p in r['alternatives'])
        need(len(q)==4 and len(moves)==len(set(moves)) and not set(q)&set(moves),'invalid alternatives')
        d[q]=moves
    return d
def replace(root,alternatives,tried):
    if len(root)!=4:return root
    for w in alternatives.get(root,()):
        if w not in tried:return root[:-1]+(w,)
    return root
def build(seeds):
    earlier={}
    with open('logs/H9-17-9-trial.csv')as f:
        for b,w,*r in csv.reader(f):
            need(r[1]=='17'and r[4]=='H9','wrong pilot')
            earlier[b,w]=dict(result=r[5],visits=int(r[7]),size=int(r[14]))
    prior=defaultdict(dict)
    for t in (21,23,25):
        r=json.loads(Path('logs/H9-%d.json'%t).read_text())
        for p in r['parts']:
            _,wh,b,w=p['history'].split()
            need(wh=='H9','wrong certificate')
            prior[b][w]=(t,p['nodes'])
    # Only the published H9-I9 Black policy constrains the 35-ply front
    # here. No other Black third is removed. The number of continuations is
    # an ordering tie-breaker and does not certify a defense.
    targets={row[2]:int(row[6])for row in csv.reader(open('targets35.csv',encoding='utf-8-sig'))if row[:2]==['H9','I9']}
    need(len(targets)==21,'wrong list of long lines')
    for line in seeds:
        h,v,b,actual=line.split()
        need(h=='H8'and v=='H9'and prior[b][actual][0]==25,'not the approved H9 benchmark')
        candidates=({w for p,w in earlier if p==b}|set(prior[b]))-{actual}
        if b=='I9':candidates&=set(targets)
        def key(w):
            probe=earlier.get((b,w),{})
            horizon,cost=prior[b].get(w,(0,0))
            return (-horizon,probe.get('result')!='SAFE',cost or probe.get('visits',10**12),
                    -targets.get(w,0)if b=='I9'else 0,w)
        order=sorted(candidates,key=key)
        yield dict(head=line,alternatives=order,previous_witness={k:t for k,(t,_)in prior[b].items()},
                   prior_successful_probes=sum(earlier.get((b,w),{}).get('result')=='SAFE' for w in order))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=Path('logs/alternates.jsonl'))
    a=p.parse_args()
    data=list(build(Path('h9-h25.txt').read_text().splitlines()))
    atomic(a.out,''.join(json.dumps(r,sort_keys=True)+'\n'for r in data).encode())
    print('Ordered',len(data),'Black thirds,',sum(len(r['alternatives'])for r in data),'alternate replies')
