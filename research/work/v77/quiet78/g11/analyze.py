from quiet78.g11.routes import *
from guided78 import lookup
import ctypes as C
@lru_cache(None)
def engine():
    f=C.CDLL(str(BASE/'probe.so')).probe
    f.argtypes=[C.c_char_p]+[C.c_int]*5
    f.restype=C.c_char_p
    return f
def exam(job):
    a,d,cap,child,prep=job
    x=engine()(a,len(a),d,cap,child,prep)
    if not x:return a.hex(),None
    return a.hex(),json.loads(x)
def holes(t):return [w for w,n in t['exceptions'] if not n]
def picks():
    prefixes=['J9 G7 J10','J9 I8 I10','J9 I8 I7','J9 J10 G7','I8 G7 F6','I8 H9 G9','I8 J10 K11','I8 J10 K11 G7 F6','I8 J10 K11 G7 F6 H9 G9']
    for s in prefixes:
        q=pos('H8 G11 I9 '+s)
        previous={a[-1]for a,ws in OP.get(colored(q),[])}
        for b in dict.fromkeys([*lookup(q)[:6],*gate(q,11)[:11]]):
            if b in previous:continue
            a=q+bytes([b]);m=reply_mask(a)
            if m is None or m.bit_count()<5:continue
            yield a
def screen(acts,d,cap,child,prep,tag):
    with mp.get_context('fork').Pool(4) as pool:
        out={}
        for h,s in pool.imap_unordered(exam,[(a,d,cap,child,prep)for a in acts]):
            a=bytes.fromhex(h)
            if s is None:continue
            print(seq(a[3:]),s['misses'],seq(holes(s)[:8]),'cost',s['cost'],s['ticks'],flush=True)
            out[h]=s
        dump(BASE/(tag+'.json.gz'),out)
if __name__=='__main__':screen(list(picks()),*map(int,sys.argv[1:5]),sys.argv[5])
