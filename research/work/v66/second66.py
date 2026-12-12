"""Resume the exact remaining maximin children with longer Black time. Only the local experiment is extended."""
import maxproof66 as study
from maxproof66 import *
from advance66 import goals
import maxproof66 as current66
class Longer(EarlyBlack):
    def query_one(self,p,ms):
        if len(p)==self.depth:ms=max(ms,2600)
        return super().query_one(p,ms)
def run():
    f=actual66()
    names=[str(HOME66/n/'children') for n in ['leaders','maxproof','follow']]
    load50(f,names);current66.EarlyBlack=Longer
    t=read(HOME66/'nested.json')
    lead=next(b for b in t['parents'] if not b['shadow'])
    rows=[r for r in goals() if r['p'].startswith(lead['a'])]
    require(len(rows)==8,'not all white replies')
    attempt66(f,rows,'second',11,31,take_all=True)
    check66()
    names+=[str(HOME66/n/'children') for n in ['decisions','second']]
    load50(f,names)
    hit=[p.hex() for p in f.frontier() if rt(p) in f.trees]
    atomic(HOME66/'complete.json',dict(base=HASH65,hits=hit,labels=['leaders','maxproof','follow','decisions','second']))
    print('OVERLAP',hit,flush=True)
    state=read(import47.driver.STATE)
    print('FORMAL',state['state'],state['round'],read(MAIN/'manifest.json')['width'],flush=True)
if __name__=='__main__':run()
