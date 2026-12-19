"""Compile the legal H9–B5 work set, no Black-move filtering outside verified symmetries."""
from pathlib import Path
from itertools import product
import argparse,sys,json,collections,random
from defense import parsed,encode,need
from check import symmetry
from bank import canonical
def rows(file):
    if file.is_file():
        for line in file.read_text().splitlines():
            if line.endswith('}'):yield json.loads(line)
def proofrows(d,t,folders=None):
    files=sorted(d.glob('*/trials.jsonl')) if folders is None else [Path(folder)/'trials.jsonl' for folder in folders]
    for f in files:
        if folders is not None:need(f.is_file(),'missing job pool')
        for r in rows(f):
            if r['through']==t and r['result']=='SAFE' and 'certificate' in r and len(r['head'].split())==5:
                if Path(r['certificate']).is_file():yield parsed(r['head']),r
def allroots(d):
    roots=[parsed(x)for x in Path('h9-h25.txt').read_text().splitlines()]
    assert len(roots)==118
    return roots
from functools import lru_cache
@lru_cache(maxsize=65536)
def _ident(q):return canonical(q,14)
def ident(q):return _ident(tuple(q))
def queue(d,out,order='early'):
    seen={ident(q)for q,r in proofrows(d,33)}
    # Scheduling may examine all trials, but only checked proofs can remove work.
    prior={parsed(x['head']):x for x in rows(d/'t27/roots.jsonl')}
    costs={parsed(x['head']):x['visits']for x in rows(d/'t27/jobs.jsonl')if x['branch']>=0}
    roots=sorted(allroots(d),key=lambda q:(prior[q]['result']!='SAFE',prior[q]['visits']))
    owner={};freq=collections.Counter()
    for i,q in enumerate(roots):
        for b in range(225):
            if b in q:continue
            x=q+(b,);k=ident(x)
            if k in seen:continue
            v=costs.get(x,0)
            freq[k]+=1
            # Use a real move order with known cost when possible.
            if k not in owner:owner[k]=(i,x,v)
    def key(k):
        i,x,v=owner[k]
        if order=='early':return (i//6,-freq[k],-v,i)
        if order=='share':return (-freq[k],-v,i)
        return (-v,-freq[k],i)
    todo=[encode(owner[k][1])for k in sorted(owner,key=key)]
    print('uncovered',sum(freq.values()),'unique',len(todo),'saved',sum(freq.values())-len(todo),'verified positions',len(seen),flush=True)
    with out.open('x')as f:
        for x in todo:f.write(x+'\n')
if __name__=='__main__':queue(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
