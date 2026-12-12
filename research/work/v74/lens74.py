"""Extract only the currently relevant OR decisions and target-board omissions."""
import branch74
from drive74 import *
from collections import Counter
def report(f,book,counter,i):
    current=read(D74/('q%03d.json'%i))['frontier']
    keys=set()
    for p,paths in current.items():
        if len(p)%4:continue
        keys.add(p)
        for path in paths:
            keys.update(path[:j] for j in range(12,len(path)+1,4))
    request=D74/'src'/'focus74.json'
    if request.exists():keys.update(read(request))
    pins=V.proof_pins(True)
    def info(p):
        k=rt(p);out=dict(visits=counter[k],solved=k in f.trees,actions=[])
        if out['solved']:
            z=f.trees[k];out['black']=z[1][0] if z[0]=='v' else z[1]
            return out
        out['pin']=pins.get(board(p),[None])[0];out['forced']=tactic.block(p)
        for b,x in book.get(k,{}).items():
            a=p+bytes([b]);ws=f.rank.get(rt(a),[])[:8]
            if len(ws)!=8:continue
            mask=[w for w in ws if rt(a+bytes([w])) not in f.trees]
            floor=branch74.floors.get(k,{}).get(b,(None,))[0]
            out['actions'].append([b,ws,mask,floor])
        return out
    data={h:info(bytes.fromhex(h)) for h in sorted(keys)}
    atomic(D74/'lens.json',dict(round=i,n=len(data),rows=data))
    print('INSPECT',i,len(data),flush=True)
