from compose47 import *
def recheck(p):
    if not go():return False
    f=path47(p);z=read(f);u=load47(p);h,n=virtual(p,u)
    require(z['nodes']==n,'count')
    if h==z['digest']:return False
    require(not z['via'].startswith('compose '),'invalid composition')
    g=compile_doc(p,u)
    require(sha(cl.js(g)).hex()==h and cl.verify(g,True)==n,'replay')
    r=Referee()
    try:require(legal47(p,r,V.proof_pins(True)),'prefix')
    finally:r.close()
    with (LIB/'write.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        require(read(f)==z,'conflicting update')
        z.update(prior_digest=z['digest'],digest=h,canonical_replay=True)
        atomic(f,z)
    print('RECHECKED',seq(p[15:]),n,flush=True)
    return True
if __name__=='__main__':
    ready();jobs=[bytes.fromhex(f.stem) for f in LIB.glob('*.json')]
    with mp.get_context('fork').Pool(7,maxtasksperchild=40) as pool:
        ok=sum(pool.imap_unordered(recheck,jobs,chunksize=1))
    print('END',len(jobs),ok)
