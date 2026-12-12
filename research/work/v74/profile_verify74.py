"""Profile actual verifier stages against a saved 14,536-node input."""
from drive74 import *
import resource,sys
from collections import Counter
def replay(verifier,p,q,graph):
    times=Counter();counts=Counter()
    raw=verifier.r.ask
    def ask(*a,**kw):
        t=time.monotonic()
        v=raw(*a,**kw)
        key='ask_leaf' if 'lines'in kw else 'ask_black'
        times[key]+=time.monotonic()-t;counts[key]+=1
        return v
    verifier.r.ask=ask
    gl=V.verify_phase.__globals__
    for name in ['graph_within','check_action','verify','in_area']:
        def bind(name,old):
            def measured(*a,**kw):
                t=time.monotonic()
                v=old(*a,**kw)
                times[name]+=time.monotonic()-t;counts[name]+=1
                return v
            return measured
        gl[name]=bind(name,gl[name])
    t=time.monotonic()
    x=verifier.issue(p,q)
    require(x==graph,'profile changed receipt')
    result=dict(total=time.monotonic()-t,times=dict(times),calls=dict(counts),digest=x['digest'],nodes=x['nodes'])
    print(result,flush=True);atomic(D74/'verification-profile.json',result)
if __name__=='__main__':
    h='706162537e54'
    graph=read(D74/'claims'/(h+'.json'))
    # Use just this immutable input and the existing DB for rank equality.
    class Signed:pass
    obj=Signed();obj.rank={}
    p=bytes.fromhex(h)
    obj.rank={(h[:4],bytes.fromhex(k)):v for k,v in required(V,graph['graph']).items()}
    repair8.profile=bytes.fromhex(ident8());repair8.forest=obj;repair8.STORE=DB74
    with local70() as u:replay(u,p,V.from_json(graph['graph']),graph)
