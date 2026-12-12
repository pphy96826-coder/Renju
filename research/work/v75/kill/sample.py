"""Small E11 comparison. This benchmark never supplies a negative proof."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import median
from time import perf_counter
if __package__:
    from .api import search, verify
else:
    from api import search, verify

HERE = Path(__file__).resolve().parent

def sample():
    path = HERE.parent.parent/'v73'/'remaining.csv'
    rows = list(csv.DictReader(path.open(encoding='utf-8-sig')))
    out = []
    for i,r in enumerate(rows):
        empty = r['未证白应'].split()
        for w in (empty[:2] if i >= len(rows)-2 else empty[:1]):
            point = (15-int(w[1:]))*15+ord(w[0])-65
            p = bytes.fromhex(r['前缀十六进制'])+bytes([point])
            out.append(p)
    assert len(out) == len(set(out)) == 50
    return dict(input_digest=hashlib.sha256(path.read_bytes()).hexdigest(), cases=[p.hex() for p in out])

def bench(s,limit,budget):
    wins=[];ms=[];cut=0;ticks=0
    for h in s['cases']:
        p=bytes.fromhex(h)
        t=perf_counter()
        z=search(p,limit,budget)
        ms.append((perf_counter()-t)*1000)
        ticks+=z['stats']['ticks']
        cut+=z['stats']['cutoff']
        if z['status']=='WIN':
            a=verify(p,z['token'],limit)
            assert a==z['replay']
            wins.append([h,z['b'],z['d'],z['token']['sha256']])
    return dict(budget=budget,limit=limit,samples=len(ms),win_count=len(wins),cutoff=cut,total_ticks=ticks,
        median_ms=round(median(ms),3),average_ms=round(sum(ms)/len(ms),3),max_ms=round(max(ms),3),wins=wins)

if __name__=='__main__':
    doc=sample()
    search(bytes([112,64]),1,100)
    doc['runs']=[]
    for budget in (2000,10000,50000,200000):
        for lim in (9,15,19):
            row=bench(doc,lim,budget)
            print({k:v for k,v in row.items() if k!='wins'},flush=True)
            doc['runs'].append(row)
            (HERE/'sample.json').write_text(json.dumps(doc,indent=2)+'\n')
