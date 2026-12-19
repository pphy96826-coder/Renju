"""Budget a proof attempt only for open, reachable leaves of the chosen forest.
It is safe to discard the whole output of this program. Only the final parent
replay can retire an obligation. SPDX-License-Identifier: GPL-3.0-only
"""
import late_config
import argparse,json
from pathlib import Path
from defense import need,parsed,atomic,encode
from repair_tree import search
from forest import Forest
from harvest import legal

def pending(plan,requested,t,below=5,above=35,regex=''):
    import re
    graph=Forest(t)
    now={graph.k(parsed(h))for h in requested if h}
    seen=set()
    todo=[]
    for row in sorted(plan,key=lambda x:(len(x['leaves']), x['price'] or 0)):
        if graph.k(parsed(row['head'])) not in now:continue
        for h in row['leaves']:
            q=parsed(h)
            if len(q)<below or len(q)>above or regex and not re.search(regex,h):continue
            need(5<=len(q)<t and len(q)%2==1 and legal(q),'expected a real nonterminal Black decision')
            k=graph.k(q)
            if k not in seen:
                todo.append(q);seen.add(k)
    return todo

def run(a):
    d=a.d
    plan=json.loads((a.source/'plan.json').read_text())
    todo=pending(plan,a.inputs.read_text().splitlines(),a.end,a.low,a.high,a.regex)
    a.out.mkdir(exist_ok=False,parents=True)
    atomic(a.out/'queued.txt',''.join(encode(q)+'\n'for q in todo).encode())
    a.prev+=sorted(d.glob('r%d*'%a.end),key=lambda p:-p.stat().st_mtime)
    print('to refine',len(todo),flush=True)
    if todo:
        known={}
        search(a,todo,known)
        print('accepted',len(known),'of',len(todo),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('d',type=Path);p.add_argument('end',type=int,choices=(29,31,33))
    for s in ('source','inputs','out'):p.add_argument(s,type=Path)
    p.add_argument('--prev',type=Path,nargs='+',default=[])
    p.add_argument('--losses',type=Path);p.add_argument('--advice',type=Path)
    p.add_argument('--bank',type=Path,help='replay-checked cross-branch continuations')
    p.add_argument('--exe',default='build/dual');p.add_argument('--regex',default='')
    for n,v in dict(jobs=12,bits=17,cap=29000000,width=11,top=18,next=13,scout=6,slice=1120000,policy=13,shared=256,low=5,high=35).items():
        p.add_argument('--'+n,type=int,default=v)
    run(late_config.flags(p).parse_args())
