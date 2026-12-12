from join8 import *
LINES=[PATH+moves('E10 E9'),PATH[:9]+moves('J11 E8 I8 F6 E5 H11 F9 H7 E9 H9 H10 D8 G8 C9 E7 C8 B8'),
       PATH[:9]+moves('F7 E9 H6 E10 F10 I8 G8 H9 F11 J7 K6')]
if __name__=='__main__':
    f=restore2();todo,rows=window(f,LINES,['trunk'])
    print('SPLIT',len(todo),len(rows),flush=True)
    if todo:work8(f,todo,'branch',16,22,620,1)
    # Refresh the private rank view and reconstruct every affected ancestor.
    todo,rows=window(f,LINES,['branch'])
    f.propagate()
    dest=J8/'branchjoin';dest.mkdir(exist_ok=True)
    path4=PATH[:4];proved=rt(path4) in f.trees
    if proved:
        with tempfile.TemporaryDirectory(dir=J8) as td:
            u=Local8(td)
            try:
                proof=u.issue(path4,f.trees[rt(path4)])
                rows.append(dict(path=path4.hex(),closed=True,proofs=[proof],gaps=[],counts={},seconds=0))
                print('WHITE4',seq(path4),proof['nodes'],flush=True)
            finally:u.close()
    atomic(dest/'plan.json',dict(paths=[v['path'] for v in rows],chunk=1,profile=ident8()))
    for i,x in enumerate(rows):
        (dest/(str(i)+'.json.gz')).write_bytes(gzip.compress(js(dict(profile=ident8(),items=[x])).encode(),mtime=0))
    atomic(dest/'summary.json',dict(complete=True,labels=['trunk','branch'],open=[q.hex() for q in todo],proofs=len(rows),white4=proved))
    print('STITCHED',len(todo),len(rows),proved,flush=True)
