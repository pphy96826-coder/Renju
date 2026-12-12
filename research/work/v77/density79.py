from allsource79 import *
from array import array
import ctypes as C
def volume(pair):
    a,b=pair
    if b:
        claims=[bytes.fromhex(h)for h in readfile(DATA/(b+'.json'))['depths']]
    else:
        claims=[tr.OPENING+bytes([x])for x in range(225)if x not in tr.OPENING]
    lib=C.CDLL(str(HERE/'density79.so'))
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
    result={}
    for w in {q[1] for q in claims}:
        Q=[q for q in claims if q[1]==w]
        raw=lib.calc79(obj,b''.join(Q),len(Q));require(raw,a+' lookup')
        data=list(map(int,raw.split()))
        require(len(data)==713 and sum(data[450:675])==sum(data[675:711]),'wrong finish')
        require(sum(data[:225])+sum(data[450:675])==len(Q)+data[-1],'tree balance')
        result[name(w)]=data
    lib.release79(obj);print(a,len(claims),flush=True)
    return result
def run():
    tag,ps,left=snapshot();require(not left,'scope')
    acc={}
    with mp.get_context('fork').Pool(15)as pool:
        for z in pool.imap_unordered(volume,ps+[('E11',None)]):
            for w,v in z.items():acc[w]=[a+b for a,b in zip(acc.get(w,[0]*len(v)),v)]
    require(len(acc)==8,'eight')
    tr.write(DATA/'density79.json',{w:dict(black=t[:225],critical=t[225:450],win=t[450:675],length=t[675:711],ordinary=t[711],edges=t[712])for w,t in acc.items()})
    for w,t in sorted(acc.items()):print(w,sum(t[:225]),sum(t[225:450]),sum(t[450:675]))
if __name__=='__main__':run()
