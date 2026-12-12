"""Pair the same 3 known trees and proposals in both orders. Both complete outputs must pass full replay."""
from sweep46 import *
def baseline(q,t,b):
    if 'subs' not in t:return t
    a=q+bytes([t['black']])
    z=rescue.rescue(C.cover(dict(path=a.hex(),order=[],lines=[l for l,h in t['groups']])))
    gaps=list(points(int(z['missing'],16)))
    require(set(gaps)<=set(map(int,t['subs'])),'lost reply')
    return dict(black=t['black'],groups=z['hits'],subs={str(w):baseline(a+bytes([w]),t['subs'][str(w)],b) for w in gaps})
def bench():
    C.init();root(C.judge)
    try:
        rows=[]
        for reverse in [False,True]:
            for w in moves('F8 H6 A15' if reverse else 'A15 H6 F8'):
                t=readproof(w);q=P7+bytes([w]);pair={}
                for mode in (['batch','classic'] if reverse else ['classic','batch']):
                    b=Batch()
                    try:
                        start=time.monotonic()
                        u=(verify_hits if mode=='batch' else baseline)(q,t,b);dt=time.monotonic()-start
                        doc=compile_doc(q,u);n=cl.verify(doc,True)
                        data=dict(nodes=n,candidates=dt,total=time.monotonic()-start,digest=sha(cl.js(doc)).hex(),stats=dict(b.count))
                        pair[mode]=data
                        print(co(w),reverse,mode,n,round(dt,3),round(data['total'],3),flush=True)
                    finally:b.close()
                require(pair['classic']['nodes']==pair['batch']['nodes']==read(PROOFS/(str(w)+'.json'))['n'],'scope changed')
                rows.append(dict(key=co(w),reverse=reverse,methods=pair))
        atomic(OUT/'compared.json',dict(cases=rows,passed=True,judge=read(OUT/'scan.json')['judge'],source=sha((OUT/'discover').read_bytes()).hex()))
    finally:C.judge.close()
if __name__=='__main__':bench()
