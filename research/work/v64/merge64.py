"""Stage only real replacements and direct joins. A skipped old subtree is never counted as a new proof."""
from jump64 import *
def run():
    f=load64()
    raw={rt(p):p for p in f.frontier()};parents={k:f.paths[k] for k in f.gaps}
    before=set(f.ready)
    base=set(f.trees)
    verified=[];attached=[];traces=[]
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Local8(td);u.counts=Counter()
        try:
            for file in sorted((HOME64/'attempts').glob('*.gz')):
                doc=json.loads(gzip.decompress(file.read_bytes()))
                if not doc['claim']:continue
                claim=doc['claim'];g=claim['graph'];p=bytes(g['path']);root=V.from_json(g)
                require(u.issue(p,root)==claim,'replay differs')
                verified.append(dict(source=file.name,path=p.hex(),digest=claim['digest'],nodes=claim['nodes']))
                def attach(q,node):
                    key=rt(q)
                    if key in base or key in f.trees:return
                    if key in raw or key in parents:
                        alt=key in parents and (node[0]!='g' or node[1]!=f.actions[key])
                        if key in raw or alt:
                            path=raw.get(key) or parents[key]
                            c=u.issue(path,node)
                            print('RECEIPT',seq(path),seq([node[1]]) if node[0]=='g' else node[0],c['nodes'],alt,flush=True)
                            attached.append(dict(kind='replace' if alt else 'direct',source=file.name,p=path.hex(),old=f.actions.get(key),claim=c))
                            f.trees[key]=node
                            return
                    if node[0]=='g':
                        for v,z in node[3].items():attach(q+bytes([node[1],v]),z)
                attach(p,root)
        finally:u.close()
    locked64();f.propagate()
    left={rt(p):p for p in f.frontier()}
    require(before<=set(f.ready) and set(left)<=set(raw),'lost coverage')
    skipped=[];direct=[]
    for k in set(raw)-set(left):
        if k in f.trees:direct.append(raw[k].hex())
        else:skipped.append(raw[k].hex())
    covered=cover_actual(f);new=set(f.ready)-before
    stats=dict(remaining=len(left),parents=len(f.ready),open=len(f.gaps),bypassed=[f.paths[k].hex() for k in f.bypassed],direct=sorted(direct),superseded=sorted(skipped),promoted=sorted(f.paths[k].hex() for k in new))
    print('PROJECTION',stats,flush=True)
    out=dict(base=HASH63,profile=ident8(),verified=verified,attached=attached,stats=stats,cover=covered,frontier=sorted(p.hex() for p in left.values()),pressure=report8(f))
    atomic(HOME64/'stage.json',out)
    print('REPLAYED',len(verified),len(attached),flush=True)
if __name__=='__main__':run()
