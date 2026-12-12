from trunk8 import *
def sealpath(labels,folder,lines=[PATH]):
    f=restore2()
    for i in range(80):
        if all((J8/x/'summary.json').exists() for x in labels):break
        require(live8(),'paused');time.sleep(1)
    todo,records=window(f,lines,labels)
    f.propagate()
    p=PATH[:4]
    if rt(p) in f.trees:
        with tempfile.TemporaryDirectory(dir=J8) as td:
            u=Local8(td)
            try:
                x=u.issue(p,f.trees[rt(p)])
                print('WHITE4',seq(p),x['nodes'],x['digest'],flush=True)
                records.append(dict(path=p.hex(),closed=True,proofs=[x],gaps=[],counts={},seconds=0))
            finally:u.close()
    dest=J8/folder;dest.mkdir(exist_ok=True)
    require(not (dest/'summary.json').exists(),'immutable')
    atomic(dest/'plan.json',dict(paths=[v['path'] for v in records],chunk=1,profile=ident8()))
    for i,x in enumerate(records):
        (dest/(str(i)+'.json.gz')).write_bytes(gzip.compress(js(dict(profile=ident8(),items=[x])).encode(),mtime=0))
    atomic(dest/'summary.json',dict(complete=True,labels=labels,open=[q.hex() for q in todo],proofs=len(records),white4=rt(p) in f.trees))
    print('HELD',len(todo),len(records),flush=True)
    return f,todo
if __name__=='__main__':sealpath(['trunk'],'joined')
