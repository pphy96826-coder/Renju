from wider80 import *
from long78 import raw as deep
@lru_cache(1500000)
def code(q):return quickcanon(q)[0]
def patch(q):
    d=min(35-len(q),19)
    t,c=query(q,min(d,17),75000,9,must(q))
    if not t:t,c=query(q,d,330000,12,must(q))
    if not t:t,s=deep(q,min(23,35-len(q)),440000,mode=9,prep=2,width=9,quiet=7,replay=1000000)
    return q.hex(),t,0
def run():
    jobs={}
    done={code(bytes.fromhex(h))for h,t,*_ in take('w0')+take('s0')}
    for f in ('extra','hard','bonus','scouts','ranks'):done.update(code(bytes.fromhex(h))for h in fetch(f))
    for h,z in take('p1').items():
        if not z or z['misses']>13:continue
        for w,t in z['exceptions']:
            if not t:
                q=bytes.fromhex(h)+bytes([w])
                if code(q)not in done:jobs[code(q)]=q
    s=time.monotonic()
    print('extra',len(jobs),flush=True)
    with mp.get_context('fork').Pool(107)as pp:
        store=list(pp.imap_unordered(patch,jobs.values(),chunksize=2))
        save('w1',store)
        print('repair',sum(bool(t)for h,t,c in store),round(time.monotonic()-s,1),flush=True)
if __name__=='__main__':run()
