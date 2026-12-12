"""Generate candidate compact rows only. Every final item is cut and replayed."""
from patterns9 import *
from fastverify78.run import encode
@lru_cache(None)
def preflight():
    f=C.CDLL(str(BASE/'preflight.so')).replay78
    f.argtypes=[C.c_char_p,C.c_int,C.POINTER(C.c_int),C.c_int,C.POINTER(C.c_uint64)];f.restype=C.c_int
    return f
def test(q,rows):
    a=encode(rows)
    return preflight()(q,len(q),(C.c_int*len(a)).from_buffer(a),len(a),(C.c_uint64*10)()) and guard(q,rows)
def physical(a):
    m=reply_mask(a)
    if m is None or colored(a) not in OLD:return m
    B,W=mask(a[::2]),mask(a[1::2])
    if judge(B^(1<<a[-1]),W,a[-1])[0]==FIVE:return 0
    f=completions(B,W)
    return (ALL&~(B|W)) if not f else f if f.bit_count()==1 else 0
def combine(a,subs):
    t=[];ids={};children={}
    def intern(r):
        k=tuple(r)
        if k not in ids:ids[k]=len(t);t.append(r)
        return ids[k]
    q,b=a[:-1],a[-1]
    m=physical(a)
    need(m is not None and m==mask(subs),'reply coverage')
    B,W=mask(a[::2]),mask(a[1::2])
    f=completions(B,W)
    if not m:
        z=[[b,1,-2]]if judge(B^(1<<b),W,b)[0]==FIVE else [[b,3,-1]]
        need(test(q,z),'bad instant');return z
    for w in sorted(subs):
        rid=[]
        for row in subs[w]:
            r=row.copy()
            for i in range(3,len(r),2):r[i]=rid[r[i]]
            rid.append(intern(r))
        children[w]=rid[-1]
    d=2+max(t[i][1]for i in children.values())
    if len(q)+d>35:return
    if f:
        need(m==f,'forced');w=f.bit_length()-1
        v=t+[[b,d,w,children[w]]]
        if test(q,v):return v
    else:
        need(m==ALL&~(B|W),'inherited edges cannot be skipped')
        for default,_ in Counter(children.values()).most_common(6):
            r=[b,d,-3,default]
            for w,i in children.items():
                if i!=default:r.extend((w,i))
            if test(q,t+[r]):return t+[r]
def load_data(files):
    byq={}
    for name in files:
        for h,t,*_ in read(BASE/(name+'.json.gz')):
            q=bytes.fromhex(h)
            if t and (q not in byq or (t[-1][1],len(t))<(byq[q][-1][1],len(byq[q]))):byq[q]=t
    return byq
def closed(byq,path):
    a=start(path)
    subs={w:byq.get(a+bytes([w]))for w in bits(reply_mask(a))}
    miss=[w for w,t in subs.items()if not t]
    if miss:print('missing',path,seq(miss[:12]));return
    v=combine(a,subs)
    if v:
        print('closed',path,v[-1][:3],len(v));byq[a[:-1]]=v
    else:print('unsupported',path)
    return v
if __name__=='__main__':
    data=load_data(['pv'])
    closed(data,'G7 I8 G9 G8 F8 I10')
    t=closed(data,'G7 I8 G9 G8')
    q=start('G7 I8 G9')
    if t:
        print('verified',check(q.hex(),t));dump(BASE/'g9.json.gz',[[q.hex(),t,0]])
