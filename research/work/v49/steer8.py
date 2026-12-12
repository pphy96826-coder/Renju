from reroute8 import *
def start():
    f=restore2();repair8.forest=f;repair8.profile=bytes.fromhex(ident8());labels=['trunk','branch']
    targets=[p[:12] for p in LINES]
    table={bytes.fromhex(row['path']):row['rows'] for row in read(J8/'routes.json')}
    chosen=[]
    with tempfile.TemporaryDirectory(dir=J8) as td:
        u=Local8(td);u.counts=Counter()
        try:
            for p in targets:
                b=table[p][0]['move'];rr=check_action(u.r,p,b)
                require(rr,'legal');ws=u.rank8(p,b)
                require(len(ws)==8,'white 14')
                chosen.append(p+bytes([b,ws[0]]))
                print('REDIRECT',seq(p),co(b),seq(ws),flush=True)
        finally:u.close()
    todo,_=window(f,chosen,labels)
    print('SPLIT',len(todo),flush=True)
    if todo:work8(f,todo,'steer',12,20,1200,1);labels.append('steer')
    todo,rows=window(f,chosen,labels)
    f.propagate();p=PATH[:4]
    solved=rt(p) in f.trees
    if solved:
        with tempfile.TemporaryDirectory(dir=J8) as td:
            u=Local8(td)
            try:
                x=u.issue(p,f.trees[rt(p)])
                print('WHITE4',seq(p),x['nodes'],x['digest'],flush=True)
                rows.append(dict(path=p.hex(),closed=True,proofs=[x],gaps=[],counts={},seconds=0))
            finally:u.close()
    dest=J8/'rerouted';dest.mkdir(exist_ok=True)
    require(not (dest/'summary.json').exists(),'immutable')
    atomic(dest/'plan.json',dict(paths=[v['path'] for v in rows],chunk=1,profile=ident8()))
    for i,x in enumerate(rows):
        (dest/(str(i)+'.json.gz')).write_bytes(gzip.compress(js(dict(profile=ident8(),items=[x])).encode(),mtime=0))
    atomic(dest/'summary.json',dict(complete=True,labels=labels,open=[q.hex() for q in todo],proofs=len(rows),white4=solved,chosen=[p.hex() for p in chosen]))
    print('HELD',len(todo),len(rows),solved,flush=True)
if __name__=='__main__':start()

