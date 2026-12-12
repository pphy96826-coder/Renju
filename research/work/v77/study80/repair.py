"""Optional forcing-reply insertion on a template, for an off-centre White three.

The proposal has no proof status until replay on the actual prefix. The donor
and its virtual-pass continuations may fail for reasons beyond the one pair.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastverify78.run import replay
from functools import lru_cache

def substitute(t,u,v,limit=19):
    rows=[];memo={}
    def put(r):
        item=tuple(r)
        if item in memo:return memo[item]
        if r[1]>limit:raise ValueError('budget')
        k=len(rows);memo[item]=k;rows.append(r)
        return k
    def quiet(b,default,children):
        use=sorted((w,j)for w,j in children.items()if j!=default)
        d=2+max([rows[default][1]]+[rows[j][1]for w,j in use])
        return put([b,d,-3,default]+[x for p in use for x in p])
    @lru_cache(None)
    def visit(i,active):
        b,d,f,*tail=t[i]
        # For now retain only donors which avoid both interference points.
        if b in (u,v):raise ValueError('donor black needs a forced point')
        if f>=0:
            if f in (u,v):raise ValueError('intersecting black forcing path')
            j=visit(tail[0],active)
            return put([b,2+rows[j][1],f,j])
        if f!=-3:return put([b,d,f])
        def children(state):
            default=visit(tail[0],state)
            ch={w:visit(j,state)for w,j in zip(tail[1::2],tail[2::2])if w not in (u,v)}
            return default,ch
        d0,ch=children(active)
        if active:
            d1,cc=children(False)
            ch[u]=quiet(v,d1,cc);ch[v]=quiet(u,d1,cc)
        return quiet(b,d0,ch)
    root=visit(len(t)-1,True)
    if root!=len(rows)-1:raise ValueError('noncanonical root')
    return rows

def solve(q,u,v,t):
    y=substitute(t,u,v,min(19,35-len(q)))
    proof=replay(q,y)
    return y,proof
