from pathlib import Path
import sys,ctypes as C
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]))
from order import *
from guided78 import lookup
from long78.split import cut
from benchmark import dependencies
@lru_cache(None)
def native():
    f=C.CDLL(str(D/'long78.so')).quiet78
    f.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_uint64]+[C.c_int]*7
    f.restype=C.c_char_p
    return f
def solve(q,b=-1,d=23,cap=180000,prep=2,mode=9,width=7,replay=900000):
    v=native()(q,len(q),min(d,35-len(q)),cap,b,width,0,replay,mode,prep,7)
    if not v:raise ValueError(seq(q))
    z=json.loads(v)
    t=z.pop('nodes',None)
    if t:need(guard(q,t)and (b<0 or t[-1][0]==b),'wrong move')
    return t,z
def p(z):return pos('H8 F10 J8 '+z)
def outpoint(i):return cell(i)if 0<=i<225 else 'pass'if i==225 else '-'
def task(z):
    q,b,d,cap,prep,mode=z
    t,s=solve(*z)
    print(seq(q[3:]),outpoint(b),d,cap,prep,mode,'YES '+str(t[-1][:3])if t else 'no',s['ticks'],outpoint(s['refute']),s['estimate'],flush=True)
    return q.hex(),t,s,b,d,cap,prep,mode
def run(pool,items,name):
    data=[];save=[]
    for row in pool.imap_unordered(task,items):
        data.append(row)
        if row[1]:
            save.append(row[:3]);dump(D/(name+'-win.json.gz'),save)
    dump(D/(name+'.json.gz'),data)
def batch():
    jobs=[]
    for base,bs in [
        ('H10 I7 G10','I10 E10'),('J9 I9 I8','G7 H10 K7'),('J9 I7 K8','K9 H6 J6 I8'),
        ('H10 I8 K8','G8 F8'),('J9 I8 K8','G8 F8 H9 I9'),('H10 K8 I8','J9 K9'),
        ('H10','J9 H6 J6 K9 I8 I7'),('J9','H6 J6 H9 K9 K7 I9 I7')]:
        for b in pos(bs):jobs.append((p(base),b,23,250000,2,9))
    with mp.get_context('fork').Pool(3)as pool:run(pool,jobs,'first')
if __name__=='__main__':batch()
