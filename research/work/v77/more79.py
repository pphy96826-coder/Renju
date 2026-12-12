"""Evaluate second-generation fully proved templates without using partial openings."""
from library79 import *
import importlib.util
def module(path):
    spec=importlib.util.spec_from_file_location('loader_'+path,HERE/(path+'.py'))
    out=importlib.util.module_from_spec(spec);spec.loader.exec_module(out)
    return out
dt=module('direct79');ht=module('density79')
import ctypes as C
from sym.symmetry import REPS
def parallel(arg):return dt.go(arg)
def generate(args):
    D,w=args
    a='reuse-'+w
    stem='H8-'+w+'-I7'
    rec=readfile(D/(stem+'.verified.json'))
    path=D/(stem+'.proof.json.gz')
    require(rec['claims']==222 and rec['unused']==0 and rec['sha256']==hashlib.sha256(path.read_bytes()).hexdigest(),'not verified')
    require((INDEX/(a+'.bin')).exists(),'missing index')
    pair=(a,a)
    dt.readfile=ht.readfile=lambda x:rec
    lib,obj,claims=dt.volume(pair)
    dt.lib=lib;dt.obj=obj
    lib.trial79.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_int,C.c_char_p,C.c_int,C.POINTER(C.c_int)]
    points=bytes(sorted(q[3]for q in claims))
    candidates=sorted(set(tr.INV[k][p]for p in REPS if name(p)not in {name(r[1]) for r in ROOTS}for k in range(8)))
    jobs=[(pt(w),128,x,points)for x in candidates]
    with mp.get_context('fork').Pool(28)as pool:
        res={x:info for _,x,info in pool.imap_unordered(parallel,jobs)}
    require(all(z>0 for z in res[pt(w)].values()),'self')
    print('direct ready',w,flush=True)
    lib.release79(obj)
    tr.write(WORK/('parallel-'+w+'.json.gz'),dict(root=w,source_digest=rec['sha256'],density=ht.volume(pair)[w],cases=res))
    print('added',w,len(candidates),flush=True)
if __name__=='__main__':
    folder=DATA/sys.argv[1]
    jobs=[(folder,w)for w,z in readfile(folder/'summary.json')['roots'].items() if z['verified']==222]
    processes=[]
    for task in jobs:
        p=mp.get_context('fork').Process(target=generate,args=(task,))
        p.start();processes.append(p)
    for p in processes:p.join()
