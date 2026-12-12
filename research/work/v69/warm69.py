"""Prepare a content-checked cache of in-scope, immutable trial fragments."""
from forest69 import *
import pickle,io
BLOB=D69/'fragments.dat'
def context():
    return dict(base=BASE68,profile=ident8(),change=sha((D69/'change/summary.json').read_bytes()).hex(),revision=1)
def prepare69():
    t=time.monotonic()
    if BLOB.exists() and (D69/'cache.json').exists():
        f=base69();fast55.history={};blob=BLOB.read_bytes()
        require(read(D69/'cache.json')==dict(**context(),digest=sha(blob).hex()),'invalid cache')
        edges,prior,trees=Safe(io.BytesIO(blob)).load()
        src=defaultdict(dict,edges)
        f.trees.update(trees)
    else:
        f,src,prior,t=initial69()
        z=D69/'change'
        absorb(f,src,z);prior.update(past([z]))
        trees={k:v for k,v in f.trees.items() if k[0]==STEM[:2].hex()}
        edges={k:v for k,v in src.items() if k[0]==STEM[:2].hex()}
        require(len(trees)>90000 and len(edges)>600,'empty cache')
        blob=pickle.dumps((edges,prior,trees),5)
        Safe(io.BytesIO(blob)).load()
        tmp=D69/'fragments.tmp';tmp.write_bytes(blob);tmp.replace(BLOB)
        atomic(D69/'cache.json',dict(**context(),digest=sha(blob).hex()))
    parents()
    a=apply_scores(f,src);b=apply_scores(f,src,'deep-pivot.json')
    print('WARM',len(trees),len(src),len(prior),round(time.monotonic()-t,3),flush=True)
    return f,src,prior,t,a,b
if __name__=='__main__':
    data=prepare69()
    if 'run' in sys.argv:
        for _ in range(210):
            if (D69/'src/scheduler69.py').exists():break
            safe69();time.sleep(1)
        from scheduler69 import loop
        loop(data,int(sys.argv[2]))
