from allsource79 import *
from array import array
import ctypes as C
def volume(pair):
    a,b=pair
    if b:
        claims=[bytes.fromhex(h)for h in readfile(DATA/(b+'.json'))['depths']]
    else:
        claims=[tr.OPENING+bytes([x])for x in range(225)if x not in tr.OPENING]
    lib=C.CDLL(str(HERE/'direct79.so'))
    lib.create79.restype=C.c_void_p
    lib.release79.argtypes=[C.c_void_p]
    lib.load79.argtypes=[C.c_void_p,C.POINTER(C.c_int),C.c_int]
    lib.calc79.argtypes=[C.c_void_p,C.c_char_p,C.c_int]
    lib.calc79.restype=C.c_char_p
    obj=lib.create79()
    buf=array('i')
    def flush():
        if buf:require(lib.load79(obj,(C.c_int*len(buf)).from_buffer(buf),len(buf))==1,'bad volume '+a)
        del buf[:]
    for mirror in ([0,1]if a=='E11'else[0]):
        with (INDEX/(a+'.bin')).open('rb')as f:
            while True:
                try:q,t=marshal.load(f)
                except EOFError:break
                if mirror:
                    q=q.translate(tr.D4[1]);t=tr.D4[1][t]if type(t)is int else tr.turn(t,1)
                buf.append(len(q));buf.extend(q)
                if type(t)is int:buf.extend([1,-1-t])
                else:
                    j=len(buf);buf.extend([0,len(t)])
                    for row in t:buf.append(len(row));buf.extend(row)
                    buf[j]=len(buf)-1-j
                if len(buf)>500000:flush()
        flush()
    return lib,obj,claims
from sym.symmetry import REPS
import gc,os
def go(arg):
    w,b,x,points=arg
    out=(C.c_int*len(points))()
    require(lib.trial79(obj,w,b,x,points,len(points),out)==1,'trial error')
    return name(w),x,{str(r):v for r,v in zip(points,out)}
def pack(pair):
    global lib,obj
    a,b=pair;file=tmp/(a+'.json')
    if file.exists():return
    lib,obj,claims=volume(pair)
    lib.trial79.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_int,C.c_char_p,C.c_int,C.POINTER(C.c_int)]
    jobs=[]
    for w,b3 in {tuple(q[1:3])for q in claims}:
        points=bytes(sorted(q[3]for q in claims if q[1]==w))
        jobs.append((w,b3,w,points))
        for x in sorted(trials[name(w)]):jobs.append((w,b3,x,points))
    gc.collect();gc.freeze()
    count=32 if a=='clean77' else 10 if len(claims)>40 else 4
    with mp.get_context('fork').Pool(count)as pool:
        out=list(pool.imap_unordered(go,jobs))
    for w,x,case in out:
        if name(x)==w:require(min(case.values())>0,('self-check',a,w,case))
    tr.write(file,out)
    print('tested',a,len(claims),sum(v>0 for w,x,c in out for v in c.values()),flush=True)
    lib.release79(obj)
def totals():
    hits=defaultdict(dict)
    for a,b in ps:
        for w,x,v in readfile(tmp/(a+'.json')):
            require(not hits[w,x].keys()&v.keys(),'overlap')
            hits[w,x].update(v)
    for v in hits.values():require(len(v)==222,'count')
    res={}
    for w,arr in plans.items():
        res[w]=[]
        for r in arr:
            x=tr.INV[r['k']][pt(w)]
            p=hits[r['src'],x]
            sw=pt(r['src'])
            actual={name(tr.D4[r['k']][sw if int(i)==x else int(i)]):v+4 if v>0 else v for i,v in p.items()}
            require(set(actual)=={name(i)for i in range(225)if i not in (112,pt(w),pt(r['b']))},'physical scope')
            res[w].append(dict(src=r['src'],k=r['k'],ok=sum(v>0 for v in p.values()),points=actual))
    tr.write(DATA/'direct79.json.gz',res)
    for w,rs in res.items():
        best=max(rs,key=lambda r:r['ok'])
        print(w,rs[0]['ok'],best['src'],best['k'],best['ok'],flush=True)
if __name__=='__main__':
    plans=readfile(DATA/'ranks79.json')
    trials=defaultdict(set)
    for w,rs in plans.items():
        for r in rs:trials[r['src']].add(tr.INV[r['k']][pt(w)])
    tmp=DATA/'test79';tmp.mkdir(exist_ok=True)
    ps=snapshot()[1]+[('E11',None)]
    running=[]
    for pair in sorted(ps,key=lambda p:-(INDEX/(p[0]+'.bin')).stat().st_size):
        while len(running)>=12:
            running=[p for p in running if p.is_alive()]
            if len(running)>=12:time.sleep(.1)
        p=mp.get_context('fork').Process(target=pack,args=(pair,));p.start();running.append(p)
    for p in running:p.join()
    totals()
