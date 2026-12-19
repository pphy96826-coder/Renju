"""Request unsettled H8 H9 K8 I8 J7 I6 pieces. Only exact through-33 certificates
are accepted by h9_fetch.receive. This pass only chooses order and scope."""
from h9_fetch import *
from bank import canonical
from h9_catalog import position
import sys
def request(status,dest):
    base=parsed('H8 H9 K8 I8 J7 I6')
    qs=[base+parsed(r)for r in ('I9','I7')]
    g=load_graph(qs)
    avoid={canonical(parsed(f.read_text().strip()),0)for f in P('build/h9-refuted').glob('*/target.txt')}
    seen={};pending={}
    def walk(q,penalty,shifts):
        k=g.k(q)
        if seen.get(k,1000000)<=penalty:return
        seen[k]=penalty
        plan=g.choose(q)
        if not plan.price or len(q)>21:return
        if len(q)>=9:pending[k]=(penalty+min(6,max(0,len(q)-9))+(1 if plan.kind=='join'else 0),q)
        if len(q)>=21:return
        for h,src,children in g.plans.get(k,()):
            if not children or canonical(h,0)in avoid:continue
            # A sibling with an all-reply witness may be much cheaper. Compare
            # canonical boards, never point names in the wrong orientation.
            strong=len(h)==8 and canonical(h,0)in preferred
            off=not strong and (plan.kind!='join' or plan.source[1]!=src)
            if len(h)==8 and not strong:continue
            if shifts+int(off)>2:continue
            unfilled=[x for x in children if g.choose(x).price]
            delta=int(off)*10+int(len(unfilled)>12)*3+int(len(unfilled)>60)*2
            for x in unfilled:walk(x,penalty+delta,shifts+int(off))
    preferred={canonical(base+parsed(s),0)for s in ('I9 K7','I9 J6','I7 H7','I7 J6','I7 K7')}
    for q in qs:walk(q,0,0)
    reply=[encode(q)for _,q in sorted(pending.values(),key=lambda v:(v[0],len(v[1]),v[1]))]
    emit(dest,reply)
    print(len(reply),'ordered requests',dict(Counter(len(q.split())for q in reply)),flush=True)
if __name__=='__main__':request(*sys.argv[1:])
