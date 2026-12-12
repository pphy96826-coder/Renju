"""Inspect the white rank loop without registering any incomplete order."""
from force52 import *
from types import SimpleNamespace
def run():
    f=search52();q=P12;a=q+moves('J11')
    with tempfile.TemporaryDirectory(dir=HOME52) as td:
        u=Local8(td);u.counts=Counter()
        try:
            rr=check_action(u.r,q,a[-1]);legal=[w for w in rr if V.in_area(w,a)]
            print('LEGAL',len(legal),'area',V.in_area(a[-1],q),'prior',f.rank.get(rt(a)))
            class Trace:
                def query(self,*args,**kwargs):
                    z=u.e.query(*args,**kwargs);print('TOP',len(kwargs['allowed']),len(z),[(co(x['move']),x.get('eval')) for x in z][:10],flush=True);return z
            prior=[]
            for i in range(2):
                z=V.ranks(Trace(),a,legal,prior,8,180);print('RETURNED',seq(z),flush=True)
                if not z or len(z)>=8:break
                prior=z
        finally:u.close()
if __name__=='__main__':run()

