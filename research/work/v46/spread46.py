"""Per-board transfer. Every imported candidate has to replay for the new exact position."""
from f9 import *
def test(w):
    f=folder/(str(w)+'.json')
    if (PROOFS/f.name).is_file() or f.is_file() or not live():return
    p=P7+bytes([w]);start=time.monotonic();errors=[];n=0
    for old,t in donors:
        if time.monotonic()-start>7:break
        try:
            item=fit(p,t)
            n=store(w,item,'port '+co(old))
            break
        except ValueError as exc:errors.append(str(exc))
    atomic(f,dict(w=w,coord=co(w),n=n,errors=errors,seconds=round(time.monotonic()-start,4)))
    return n
if __name__=='__main__':
    with (OUT/'port.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        folder=OUT/'spread';folder.mkdir(exist_ok=True)
        r=Referee()
        try:available=root(r)
        finally:r.close()
        donors=[(v,readproof(v)) for v in moves('A15 G6 F6 H6')]
        jobs=sorted([w for w in available if w not in moves('A15 H7 G8 G6 I10 H6 F6 I6') and not (PROOFS/(str(w)+'.json')).exists()],key=lambda w:V.rate(w,P7),reverse=True)
        if sys.argv[1:]!=['full']:jobs=list(moves(' '.join(sys.argv[1:])))
        require(set(jobs)<=available,'illegal entry')
        print('JOBS',len(jobs),flush=True)
        start=time.monotonic();solved=total=0
        with mp.get_context('fork').Pool(6,maxtasksperchild=25) as pool:
            for i,n in enumerate(pool.imap_unordered(test,jobs,chunksize=1),1):
                if not live():break
                if n:solved+=1;total+=n
                if not i%12 or i==len(jobs):print('PORT',i,solved,total,round(time.monotonic()-start,2),flush=True)
        print('END',solved,total)

