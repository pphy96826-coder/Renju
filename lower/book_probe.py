"""Challenge each remaining White sixth with the archived Black seventh.
This is a search plan only. A good result on the probe cannot replace coverage
of all legal Black moves.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import json,argparse
from defense import parsed,encode,need,atomic
from check import cell,symmetry
from harvest import legal
from join33 import rebind
from attack_graph import key
from book_attack import Book

def bands(path,end):
    found={}
    for line in path.read_text().splitlines():
        k,n,*data=map(int,line.split())
        if n+2*k>end or n not in (5,7):continue
        q=tuple(data[:n]);w=set(data[n:])
        need(not w.intersection(q) and all(0<=i<225 for i in w),'bad mask')
        sig=key(q)
        if sig in found:
            ref,remaining=found[sig]
            t=rebind(q,ref)
            remaining.intersection_update(symmetry(x,t) for x in w)
        else:found[sig]=q,w
    return found

def allowed(q,table):
    if key(q)not in table:return set(range(225))-set(q)
    h,w=table[key(q)];t=rebind(h,q)
    return {symmetry(x,t)for x in w}

def route(b,q,table):
    need(len(q)==5 and legal(q),'a legal Black fifth is required')
    b.path(q);moves=[]
    for w in sorted(allowed(q,table)):
        h=q+(w,)
        if not legal(h):continue
        i=b.path(h)
        if not i:continue
        black,depth,_,_=b.node(i)
        z=h+(black,)
        if not legal(z):continue
        moves.append(dict(head=encode(z),white=cell(w),attack=cell(black),longest=6+depth,
                          allowed=len(allowed(z,table))))
    moves.sort(key=lambda r:(-r['longest'],-r['allowed'],r['white']))
    return moves
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('graph',type=Path);a.add_argument('out',type=Path)
    a.add_argument('--end',type=int,choices=(31,33),default=31)
    a.add_argument('--book',type=Path,default=Path('build/upper-index.bin'))
    a.add_argument('--head',action='append',required=True)
    args=a.parse_args()
    b=Book(args.book);table=bands(args.graph/'survivors.txt',args.end)
    out=args.out;out.mkdir(exist_ok=False)
    probes=[];work=[]
    for head in args.head:
        moves=route(b,parsed(head),table)
        probes.extend(moves);print(head,len(moves),[(m['white'],m['attack'],m['allowed'])for m in moves[:4]])
        work.append(dict(head=head,price=len(moves),leaves=[r['head']for r in moves]))
    atomic(out/'plan.json',json.dumps(work).encode())
    atomic(out/'candidates.json',json.dumps(probes).encode())
    atomic(out/'heads.txt',''.join(h+'\n'for h in args.head).encode())
