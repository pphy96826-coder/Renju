"""Inspect a compulsory tactical block omitted by the ordinary move selector."""
from ladder52 import *
from pilot50 import step
P12=bytes.fromhex('704061427f52624460434146')
def run():
    f=search52();q=P12
    with tempfile.TemporaryDirectory(dir=HOME52) as td:
        u=Local8(td);u.counts=Counter()
        try:
            good=[i for i in range(225) if i not in q and V.in_area(i,q) and check_action(u.r,q,i)!=None]
            print('ACCEPTED',seq(good),flush=True);assert good==list(moves('J11'))
            b=good[0];result=step(u,q,b)
            print('FORCED',result,flush=True)
            if result is not None:atomic(HOME52/'block.json',result)
            if result and not result['miss']:
                t=('g',b,tuple(result['ws']),{w:u.lookup(q+bytes([b,w])) for w in result['ws']})
                claim=u.issue(q,t)
                import repair51
                repair51.HOME51=HOME52;repair51.receipt({rt(q):claim},'forced')
                print('ISSUED',claim['nodes'],flush=True)
        finally:u.close()
if __name__=='__main__':run()

