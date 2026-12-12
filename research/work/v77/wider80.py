from boot80 import *
@lru_cache(None)
def wider():
    f=C.CDLL(str(HERE/'quiet78/w80/probe.so')).probe
    f.argtypes=[C.c_char_p]+[C.c_int]*5
    f.restype=C.c_char_p
    return f
def widen(a):
    x=wider()(a,len(a),25,480000,71000,2)
    return a,json.loads(x) if x else None
def run():
    s=time.monotonic()
    pi=take('p0');rk=take('r0')
    jobs=[]
    for h,z in pi.items():
        a=bytes.fromhex(h);bs=grades(rk,a[:-1])
        if z and z['misses']>7 and ((a[-1]in bs[:3]) or len(a)==5 and name(a[-1])in ('H7','I8')):jobs.append(a)
    print('start',len(jobs),flush=True)
    jobs.sort(key=lambda a:-len(a))
    with mp.get_context('fork').Pool(88)as pool:
        res={}
        for a,z in pool.imap_unordered(widen,jobs):
            res[a.hex()]=z
            if len(res)%120==0:print('widen',len(res),Counter(z['misses']if z and z['misses']<14 else -1 for z in res.values()),round(time.monotonic()-s,1),flush=True)
        save('p1',res)
    print('end',len(res),round(time.monotonic()-s,1),flush=True)
if __name__=='__main__':run()
