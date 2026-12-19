"""Drop a refuted W4 only from scheduling at eligible horizons.
A rejection can never supply a single Black coverage obligation.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import argparse,gzip,json
from defense import parsed,encode,atomic,need,digest
from bank import canonical
from check import cell,symmetry
from join33 import rebind

def register(work,proof,head,end,engine):
    from attack_proof import tag,replay
    q=parsed(head)
    need(len(q)==4 and q[:2]==parsed('H8 H9'),'expected a real fourth move')
    data=proof.read_bytes();obj=json.loads(gzip.decompress(data))
    report=replay(obj,end,engine,[q])
    actual=report['bounds'][encode(q)]
    record=obj['nodes'][tag(q)]
    attack=symmetry(record['black'],rebind(parsed(record['head']),q))
    key=digest(data);folder=work/'refuted'
    atomic(folder/(key+'.json.gz'),data)
    info=dict(head=encode(q),through=actual,black=cell(attack),sha256=key,checks=report['checks'])
    atomic(folder/(key+'.checked'),json.dumps(info,sort_keys=True).encode())
    print('PASS',info,flush=True)

def read(work):
    active={}
    for f in sorted((work/'refuted').glob('*.checked')):
        row=json.loads(f.read_text());q=parsed(row['head']);t=row['through']
        need(len(q)==4 and q[:2]==parsed('H8 H9') and len(set(q))==4 and
             isinstance(t,int)and t%2 and 5<=t<=33,'bad W4 record')
        need(f.stem==row['sha256']and digest(f.with_suffix('.json.gz').read_bytes())==f.stem,'changed W4 evidence')
        key=canonical(q,0)
        if key not in active or t<active[key]['through']:active[key]=row
    return active

def remaining(choices,t,refuted):
    valid=[q for q in choices if refuted.get(canonical(q,0),{}).get('through',99)>t]
    # A complete negative set needs a new White proposal. Never mistake an
    # empty list of proposals for a proven Black third.
    need(valid,'all registered fourth moves refuted for '+encode(choices[0][:3]))
    return valid

def owners(q,keys):
    positions=(q+(b,)for b in range(225)if b not in q)
    need(len(keys)==225-len(q),'incomplete opening')
    return zip(keys,positions)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path);p.add_argument('proof',type=Path)
    p.add_argument('head');p.add_argument('through',type=int,choices=(29,31,33))
    p.add_argument('--engine',type=Path,default=Path('build/upper/v75'))
    a=p.parse_args();register(a.work,a.proof,a.head,a.through,a.engine)
