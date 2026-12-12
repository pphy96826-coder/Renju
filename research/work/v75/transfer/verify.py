"""Independent validator of executable, self-contained strategy bundles."""
import ctypes as C
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from array import array

TAG = 'renju-transfer-75/v1'
N=225
PASS=225
def need(ok,why):
    if not ok:raise ValueError(why)
def nat(x,limit=N):
    return type(x) is int and 0<=x<limit
def moves(v):
    return type(v) is list and all(nat(x) for x in v) and sorted(set(v))==v
def digest(body):
    return hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def check_input(p,limit):
    need(type(p) is bytes and len(p)%2==1 and len(p)<=33 and p[0]==112 and max(p)<N
         and len(p)==len(set(p)),'real odd prefix from H8 required')
    need(type(limit) is int and 1<=limit<=19,'horizon')
def validate(rows):
    """Rows are a postorder DAG. Terminal / fork / forced / universal are distinct."""
    need(type(rows) is list and rows,'missing template')
    used=set()
    for i,row in enumerate(rows):
        need(type(row) is list and len(row)>=3 and all(type(x) is int for x in row),'node')
        b,d,f,*rest=row
        need(nat(b) and 1<=d<=19 and d%2 and -3<=f<N,'action or depth')
        if f==-2:need(not rest and d==1,'bad instant win')
        elif f==-1:need(moves(rest) and len(rest)>=2 and d==3 and b not in rest,'bad winning points')
        else:
            if f==-3:
                need(len(rest)%2==1 and moves(rest[1::2]) and b not in rest[1::2],'white map')
                refs=rest[::2]
            else:
                need(len(rest)==1 and f!=b,'forced encoding')
                refs=rest
            need(all(nat(j,i) for j in refs) and 2+max(rows[j][1] for j in refs)==d,'cycle or distance')
            used.update(refs)
    need(len(used)==len(rows)-1,'disconnected template')
def dense(rows):
    a=array('i')
    need(a.itemsize==C.sizeof(C.c_int),'integer representation')
    for b,d,f,*rest in rows:
        a.extend((b,d,f))
        child=[rest[0] if f==-3 else 0]*(N+1)
        if f==-3:
            for w,j in zip(rest[1::2],rest[2::2]):child[w]=j
        if f>=0:child[f]=rest[0]
        if f==-1:
            for w in rest:child[w]=1
        a.extend(child)
    return a
@lru_cache(maxsize=1)
def load():
    lib=C.CDLL(str(Path(__file__).with_name('libreplay75.so')))
    lib.replay75.restype=C.c_int
    lib.replay75.argtypes=[C.c_char_p,C.c_int,C.POINTER(C.c_int),C.c_int,C.c_int,C.c_char_p,
                           C.c_int,C.POINTER(C.c_uint8),C.POINTER(C.c_int64)]
    return lib
def replay(p,rows,limit,candidates):
    check_input(p,limit)
    validate(rows)
    need(moves(candidates) and not set(p).intersection(candidates),'invalid candidates')
    data=dense(rows)
    buf=(C.c_int*len(data)).from_buffer(data)
    stats=(C.c_int64*3)()
    res=(C.c_uint8*len(candidates))()
    code=load().replay75(p,len(p),buf,len(rows),limit,bytes(candidates),len(candidates),res,stats)
    need(code==1,'invalid replay prefix or options '+str(code))
    return [w for w,v in zip(candidates,res) if v],dict(nodes=stats[0],white=stats[1],full=stats[2])
def verify(p,token,limit=19):
    check_input(p,limit)
    need(type(token) is dict and set(token)=={'kind','p','rows','covered','digest'},'token fields')
    need(token['kind']==TAG and token['p']==p.hex(),'wrong prefix or profile')
    need(token['digest']==digest({k:v for k,v in token.items() if k!='digest'}),'broken binding')
    rows=token['rows']
    covered=token['covered']
    need(moves(covered) and covered,'no positive claim')
    result,stats=replay(p,rows,limit,covered)
    need(result==covered,'invalid white claim')
    b,d=rows[-1][:2]
    return dict(covered=result,b=b,d=d,depths={w:d for w in result},stats=stats)
