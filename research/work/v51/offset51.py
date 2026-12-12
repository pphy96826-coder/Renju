"""Promote only verified Black alternatives and exact frontier gains from local mappings."""
from seal51 import *
def replace_internal(f,labels):
    result={};bypass=set()
    for name in labels:
        for item in pack(str(HOME51/name)):
            if not item['closed']:continue
            x,=item['proofs'];q=bytes(x['graph']['path']);k=rt(q)
            if k not in f.gaps or len(q)<6:continue
            t=V.from_json(x['graph'])
            if t[0]!='g':continue
            a=f.paths[k]+bytes([f.actions[k]])
            old=[a+bytes([w]) for w in f.gaps[k]]
            if any(rt(p) in f.paths for p in old):continue
            s=q+bytes([t[1]]);require(list(t[2])==f.rank[rt(s)][:8],'unfrozen alternative')
            r=Referee()
            try:require(verify(r,q,x['graph'],8,required(V,x['graph']),V.proof_pins(True),35)==x['nodes'],'alternative')
            finally:r.close()
            result[q.hex()]=dict(label=name,was=a[-1],now=t[1],removed=[p.hex() for p in old],digest=x['digest'])
            f.actions[k]=t[1];f.source[k]=rt(s);f.ordered[k]=list(t[2][:4]);f.trees[k]=t;f.propagate()
            require(k in f.ready,'promotion failed')
            bypass.update(map(rt,old))
    return result,bypass
def final():
    f=fast51();first=read(HOME51/'result/delta.json')
    labels=['reflection','transfers','windows']
    for label in labels:require(read(HOME51/label/'summary.json')['complete'],'partial')
    seal(f,sys.argv[1],first['labels']+labels,first['stage'],labels)
if __name__=='__main__':final()
