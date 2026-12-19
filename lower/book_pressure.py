"""Make a White ordering prior from the remaining branches of an upper policy.
An untested line earns a scheduling score only. It never closes a White proof.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from collections import Counter
import argparse,json,math
from book_attack import Book
from book_probe import allowed
from attack_graph import key
from check import cell,symmetry
from join33 import rebind
from defense import parsed,encode,need,atomic
from harvest import legal

def masks(paths,end,first=5):
    table={}
    for path in paths:
        with (path/'survivors.txt').open()as stream:
            for line in stream:
                k,n,*m=map(int,line.split())
                if n<first or n+2*k>end:continue
                q=tuple(m[:n]);z=set(m[n:])
                need(len(q)==n and not z.intersection(q) and all(0<=v<225 for v in z),'invalid mask')
                addr=key(q)
                if addr in table:
                    src,old=table[addr];orient=rebind(q,src)
                    old.intersection_update(symmetry(x,orient)for x in z)
                else:table[addr]=q,z
    return table

class Planner:
    def __init__(self,b,m,t):
        self.b=b;self.table=m;self.end=t;self.best={};self.waves=Counter()
    def walk(self,q,ix):
        """Measure unresolved descendants when Black follows exactly this book path."""
        b,depth,default,edges=self.b.node(ix)
        need(b==q[-1],'wrong book move')
        if key(q)not in self.table or len(q)>=self.end:
            self.waves[len(q)]+=1
            # A missing mask may just mean the index has not reached this
            # branch. Count one frontier, never presume all children alive.
            return (1,0,len(q))
        choices=allowed(q,self.table)
        if not choices:return (0,0,len(q))
        best=None;cnt=0;paths=0;last=len(q)
        for w in sorted(choices):
            h=q+(w,)
            child=edges.get(w,default)
            if not child:
                # Implicit non-block needs independent replay before elimination.
                continue
            move,d,_,_=self.b.node(child);nextq=h+(move,)
            if not legal(nextq):continue
            gaps,branches,seen=self.walk(nextq,child)
            if not gaps:continue
            cnt+=1;paths+=gaps;last=max(last,seen)
            # Favor distributed open replies over one long tactical chain.
            # A different Black choice can still beat every candidate.
            value=(min(len(h)+d,35),min(seen,self.end),math.log2(1+branches)+.55*math.log2(gaps),-w)
            if best is None or value>best[0]:best=(value,w)
        if best is not None:
            self.best[q]=dict(move=best[1],frontier=paths,choices=cnt,reach=last)
        return paths,cnt,last
    def trace(self,root):
        ix=self.b.path(root)
        self.walk(root,ix)
        answer=[]
        for h,stats in self.best.items():
            if len(h)!=len(root)+2 or h[:-2]!=root:continue
            answer.append((stats['frontier'],stats['choices'],stats['reach'],cell(h[-2]),cell(h[-1]),cell(stats['move'])))
        return sorted(answer,reverse=True)
    def hints(self,limit):
        return ''.join(' '.join(map(str,((self.end-len(q))//2,1,x['move'],*q)))+'\n'
          for q,x in sorted(self.best.items())if len(q)<=limit and len(q)<self.end)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('roots',type=Path);p.add_argument('out',type=Path);p.add_argument('graphs',nargs='+',type=Path)
    p.add_argument('--book',type=Path,default=Path('build/upper-index.bin'))
    p.add_argument('--end',type=int,required=True,choices=(31,33))
    p.add_argument('--last',type=int,default=21)
    a=p.parse_args();model=Planner(Book(a.book),masks(a.graphs,a.end),a.end)
    a.out.mkdir(exist_ok=False)
    records={}
    for item in a.roots.read_text().splitlines():
        if not item:continue
        record=model.trace(parsed(item));records[item]=record
        if record:print(item,len(record),record[:5])
    print('frontiers by ply',dict(model.waves),'advisory positions',len(model.best))
    atomic(a.out/'summary.json',json.dumps(records).encode())
    atomic(a.out/'hints.txt',model.hints(a.last).encode())
    atomic(a.out/'ranked.json',json.dumps({encode(q):s for q,s in model.best.items()}).encode())
