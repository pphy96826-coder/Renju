from rules76 import *
from probe import raw
import gc
gc.disable()
def pending():
    data=read(OUT/'cert.json.gz')['proofs']
    PRIOR.clear()
    keys={key(bytes.fromhex(h) if t else bytes.fromhex(h)[:-1]) for h,t,_ in data}
    opts={bytes.fromhex(h)for h,t,_ in data if not t}|{p for p,m in E.values()}
    todo={}
    for a in opts:
        for w in bits(required(a)):
            q=a+bytes([w]);k=key(q)
            if k not in keys:todo[k]=q
    return list(todo.values())
def hunt(q):
    t,c=raw(q,15,12500,8)
    if not t:
        t,c2=raw(q,19,200000,12);c+=c2
    return q.hex(),t,c
def run(n):
    todo=pending()
    start=time.monotonic();print('pending',len(todo),flush=True)
    with mp.get_context('fork').Pool(n)as pool:
        out=list(pool.imap_unordered(hunt,todo,chunksize=4))
    left=[h for h,t,c in out if not t]
    print('last',len(left),sum(x[2]for x in out),time.monotonic()-start,flush=True)
    write(OUT/'patch2.json.gz',out)
if __name__=='__main__':run(int(sys.argv[1]))
