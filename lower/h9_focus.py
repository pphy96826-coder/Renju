"""Opening scheduling only. This module does not create proof records."""
import json
from pathlib import Path
from bank import canonical
from forest import Forest
from defense import parsed
from functools import lru_cache

@lru_cache(1024)
def mate_hints(path,mtime,size):
    result=set()
    for st in path.read_text().splitlines():
        row=json.loads(st);h=parsed(row['head'])
        if len(h)%2 or h[:2]!=(112,97) or not(6<=len(h)<=16):continue
        for v in row.get('options',()):
            score=str(v.get('eval',''))
            if score.startswith('+M') and score[2:].isdigit() and 0<int(score[2:])<=33-len(h):
                result.add(canonical(h,0));break
    return result

def configure(g,s):
    from h9_refuted import install
    install(g)
    g.strong={}
    for k,(q,moves)in s.options.items():
        if len(q)==7 and s.budgets.get(k,0)>=12000000:
            for i,w in enumerate(moves):
                if w not in q:g.strong.setdefault(canonical(q+(w,),0),i)
    g.black_hints=set()
    for p in Path('build/h9-attack-ranks').glob('*.jsonl'):
        st=p.stat()
        g.black_hints.update(mate_hints(p,st.st_mtime_ns,st.st_size))

def white_eight(g,h,children,pieces,unique):
    # Do not let a warning about one replaceable W10 recommendation erase
    # every benefit of a deep W8 ranking or solved Black obligations.
    k=canonical(h,0)
    live=[(x,p)for x,p in zip(children,pieces) if p.price]
    stall=min(sum(g.stuck(x)for x in unique.values()),15)
    cost=sum(Forest.cost(g,x)for x in unique.values())+stall*170+len(live)*65
    odd,even=g.risks
    indirect=sum(1 for _,p in live if p.price>=g.WARNING)
    direct=sum(1 for x,_ in live if g.k(x) in odd)
    # Black PV, minus-mate signs and solver failures never enter g.dead.
    # An all-positive proof always has an exact zero outside this function.
    cost+=min(5,indirect)*720+min(6,direct)*6700
    ix=getattr(g,'strong',{}).get(k)
    if ix is not None:cost+=min(5,ix)*280
    if k in even or k in getattr(g,'black_hints',()):cost+=g.WARNING
    return cost
