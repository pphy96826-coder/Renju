"""Replay the on-disk shallow J8 strategy and this round's new parent merges using a fresh judge."""
from progress44 import *
from replay43 import validate
def reopen():
    folder=D/'r7'
    z=status()
    require(z['round']==7 and not z['errors'] and z['roots']['7052']['shallow_j8']==7394,'no durable J8')
    require(all('skip' in t['launch'] for t in z['roots'].values()),'not ready')
    graph=Graph.__new__(Graph)
    graph.id=sha(js(spec(4,35)).encode())
    graph.db=sqlite3.connect((Y/'graph.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=8)
    judge=Referee();pins=V.proof_pins(True)
    out=[];seen=set()
    try:
        for h,root in z['roots'].items():
            raw=(MAIN/(h+'-progress.json')).read_bytes()
            doc=json.loads(raw);ranks=doc['ranks']
            if h=='7052':
                y=read(D/'parent-7052.json');p=moves(y['parent']);obj=doc['shallow'][board(p).hex()]
                n=verify(judge,p,obj,4,ranks,pins,35)
                require(n==y['nodes'] and validate(obj,required(V,obj),graph.id,35).hex()==y['digest'],'J8')
                z['durable']=dict(source=sha(raw).hex(),nodes=n,path=seq(p),digest=y['digest'],time=doc['t'])
                print('J8',n,y['digest'],flush=True)
            for e in root['work']:
                for parent in e['joined']:
                    if parent['digest'] in seen:continue
                    seen.add(parent['digest'])
                    q=moves(parent['path']);g=graph.unpack(bytes.fromhex(parent['digest']),q);need=required(V,g)
                    require(validate(g,need,graph.id,35).hex()==parent['digest'],'parent hash')
                    require(all(ranks.get(k,[])[:len(v)]==v[:len(ranks.get(k,[]))] for k,v in need.items()),'conflicting rank')
                    n=verify(judge,q,g,4,need,pins,35)
                    require(n==parent['nodes'],'size')
                    out.append(dict(**parent,graph=g,ranks=need))
        atomic(folder/'joins.json',out)
        atomic(folder/'sample.json',z)
        print(z['utc'],len(out),'parents',sum(e['nodes'] for e in out),'nodes')
    finally:judge.close();graph.close()
if __name__=='__main__':reopen()
