"""Reconstruct the v49 checkpoint and update only ranked positions covered by fresh evidence."""
from many50 import *
import pressure8
def reachable8(p,r,pins):
    if not V.valid(p) or len(p)%2 or p[:1]!=V.H or p[1] not in read(J8/'scope.json')['order']:return False
    for i in range(2,len(p),2):
        k=board(p[:i]);b=p[i];w=p[i+1]
        if (k in pins and pins[k][0]!=b) or not V.in_area(b,p[:i]) or not V.in_area(w,p[:i+1]):return False
        if w not in (check_action(r,p[:i],b) or []):return False
    return True
def validate_stage(f,stages):
    accepted={};origins={};arb=Referee();pins=V.proof_pins(True);id50=bytes.fromhex(ident8())
    try:
        for name in stages:
            folder=U/name;meta=read(folder/'index.json')
            blob=(folder/'proved.json.gz').read_bytes()
            require(meta['hash']==sha(blob).hex() and meta['profile']==id50.hex(),'bad stage hash')
            claims=json.loads(gzip.decompress(blob));require(len(claims)==len(meta['proofs']),'stage count')
            for item in claims:
                g=item['graph'];p=bytes(g['path']);r=required(V,g)
                require(len(p) in [4,6] and p[0]==112 and p[1] in read(J8/'scope.json')['order'] and rt(p[:4]) in f.paths,'root')
                require(p[2]==f.actions[rt(p[:2])] and p[3] in f.rank[rt(p[:3])][:8] and all(p[i] in f.rank[rt(p[:i])][:8] for i in range(3,len(p),2)),'ancestor prefix')
                require(reachable8(p,arb,pins),'illegal prefix '+seq(p))
                require(all(f.rank[(p[:2].hex(),bytes.fromhex(k))][:8]==v for k,v in r.items()),'unregistered rank')
                require(meta['proofs'][seq(p)]==item['digest']==validate8(g,r,id50,35).hex() and len(g['nodes'])==item['nodes'],'content')
                if p in accepted:require(accepted[p]['digest']==item['digest'],'conflicting stage');continue
                accepted[p]=item;origins[p.hex()]=name
    finally:arb.close()
    return accepted,origins
def merge(f,accepted):
    switches={};attached=[]
    # A partially solved alternate Black 5 is retained separately. Only a complete
    # White-4 certificate can replace a current Black-5 choice.
    for p,x in accepted.items():
        if len(p)!=4:continue
        k=rt(p);t=V.from_json(x['graph']);a=p+bytes([t[1]])
        require(t[0]=='g' and list(t[2])==f.rank[rt(a)][:8],'head')
        if t[1]!=f.actions[k]:
            switches[p.hex()]=dict(old=f.actions[k],new=t[1])
            f.actions[k]=t[1];f.source[k]=rt(a);f.ordered[k]=list(t[2][:4])
        for w in t[2]:
            k2=rt(a+bytes([w]))
            require(k2 not in f.paths,'existing subtree replacement')
            f.trees[k2]=t[3][w]
    for p,x in accepted.items():
        if len(p)==6 and p[4]==f.actions[rt(p[:4])]:
            require(rt(p) not in f.paths,'unexpected candidate child')
            if rt(p) not in f.trees:f.trees[rt(p)]=V.from_json(x['graph'])
            attached.append(p.hex())
    f.propagate()
    for p,x in accepted.items():
        if len(p)==4:require(rt(p) in f.ready and V.plan_json(p,f.ready[rt(p)])==x['graph'],'different parent')
    return switches,attached
def release(name,stages):
    checks();dest=U/name;dest.mkdir(exist_ok=True)
    require(not (dest/'delta.json').exists() and not (dest/'index.json').exists(),'immutable')
    f=prior();setup(f);rankn=supplements(f,dest/'extra.json')
    before=set(f.ready);old=set(f.maximal)
    docs,origins=validate_stage(f,stages);switches,attached=merge(f,docs)
    require(before<=set(f.ready) and old<=set(f.maximal),'unplanned displacement')
    report=report8(f);atomic(dest/'pressure.json',report)
    atomic(dest/'parent-paths.json',[f.paths[k].hex() for k in f.ready])
    new=[k for k in f.maximal if k not in old]
    require(all(f.paths[k] in docs for k in new),'unrecorded root')
    summary=dict(profile=ident8(),previous=sha((F4/'delta.json').read_bytes()).hex(),roots=len(f.maximal),carried=len(old),
        parents=len(f.ready),open=len(f.gaps),missing=report['pending'],bypassed=len(f.bypassed),new=len(new),
        changes=switches,origins=origins,attached=attached,stages=stages,extra=rankn,
        all4=[seq(f.paths[k]) for k in f.ready if len(f.paths[k])==4])
    f.maximal=new
    publish(f,dest,max(1,min(len(new),6)),balanced=True)
    atomic(dest/'delta.json',summary);print('RELEASE',name,summary['all4'],summary['open'],summary['missing'],flush=True)
if __name__=='__main__':release(sys.argv[1],sys.argv[2:])

