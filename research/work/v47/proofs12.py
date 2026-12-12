"""Read only extraction of newly joined witnesses from one bounded round."""
from back11 import *
from index45 import corekey
import status12
s=status12.status()
require(s['round']==12 and s['errors']==0,'driver')
g=IndexedGraph.__new__(IndexedGraph);g.id=corekey()
g.db=sqlite3.connect((Y/'graph.sqlite3').as_uri()+'?mode=ro',uri=True)
r=Referee()
try:
    proofs={};pins=V.proof_pins(True)
    for h,z in s['roots'].items():
        frozen=read(MAIN/(h+'-progress.json'))['ranks']
        saved=read(E11/'checkpoint'/'width-v21'/(h+'-progress.json'))['ranks']
        for event in z['work']:
            for j in event['joined']:
                p=moves(j['path']);i=j['digest']
                doc=g.unpack(bytes.fromhex(i),p);req=required(V,doc)
                require(validate(doc,req,g.id,35).hex()==i and reachable(p,r,pins),'id')
                require(all(d.get(k,[])[:4]==v[:len(d.get(k,[]))] for d in [frozen,saved] for k,v in req.items()),'rank conflict')
                n=verify(r,p,doc,4,req,pins,35)
                require(n==j['nodes'],'count')
                proofs[i]=dict(graph=doc,ranks=req,root=h,nodes=n)
    atomic(HOME47/'r12'/'updates.json',dict(status=s,proofs=proofs,profile=g.id.hex()))
    print(s['utc'],len(proofs),[(h,len(t['work']),sum(a['verified'] for a in t['work'])) for h,t in s['roots'].items()])
finally:r.close();g.db.close()

