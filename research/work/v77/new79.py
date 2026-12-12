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
def generate(args):
    D,w=args
    a='reuse-'+w
    stem='H8-'+w+'-I7'
    rec=readfile(D/(stem+'.verified.json'))
    path=D/(stem+'.proof.json.gz')
    require(rec['claims']==222 and rec['unused']==0 and rec['sha256']==hashlib.sha256(path.read_bytes()).hexdigest(),'not verified')
    with (INDEX/(a+'.bin')).open('wb')as f:
        for h,t,tag in json.loads(gzip.decompress(path.read_bytes()))['proofs']:
            p=bytes.fromhex(h);marshal.dump((p if t else p[:-1],t or p[-1]),f,2)
    pair=(a,a)
    dt.readfile=ht.readfile=lambda x:rec
    lib,obj,claims=dt.volume(pair)
    dt.lib=lib;dt.obj=obj
    lib.trial79.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_int,C.c_char_p,C.c_int,C.POINTER(C.c_int)]
    points=bytes(sorted(q[3]for q in claims))
    candidates=sorted(set(tr.INV[k][p]for p in REPS if name(p)not in {name(r[1]) for r in ROOTS}for k in range(8)))
    res={}
    for x in candidates:
        if x==pt(w):
            res[x]={str(q[3]):rec['depths'][q.hex()]-4 for q in claims}
            continue
        _,_,res[x]=dt.go((pt(w),128,x,points))
    lib.release79(obj)
    tr.write(WORK/('direct-'+w+'.json.gz'),dict(root=w,source_digest=rec['sha256'],density=ht.volume(pair)[w],cases=res))
    print('added',w,len(candidates),flush=True)
if __name__=='__main__':
    folder=DATA/sys.argv[1]
    jobs=[(folder,w)for w,z in readfile(folder/'summary.json')['roots'].items() if z['verified']==222]
    with mp.get_context('fork').Pool(min(12,len(jobs)))as pool:pool.map(generate,jobs)
