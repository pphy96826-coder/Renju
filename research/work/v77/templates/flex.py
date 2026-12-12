"""Reorder the previously proved strategies at changed White defenses, without search."""
import donate as d
from donate import *

@lru_cache(None)
def cpp():
    f=C.CDLL(str(D/'repair77.so')).repair77
    f.argtypes=[C.c_char_p,C.c_int,C.POINTER(C.c_int),C.c_int,C.c_int]
    f.restype=C.c_char_p
    return f

def encode(t,M):
    a=array('i')
    for v in t:
        z=v.copy();z[0]=M[v[0]]
        if v[2]>=0:z[2]=max(0,M[v[2]])
        elif v[2]==-3:
            for i in range(4,len(v),2):z[i]=M[v[i]]
        a.append(len(v));a.extend(z)
    return a

def flex(q):
    B,W=BW(q);lock=PINS.get(colored(q),-1);allowed={lock}if lock>=0 else set(d.originals[q])
    threat=completions(W,B,False)
    if threat and not completions(B,W):
        blocks=set(bits(threat))
        if len(blocks)>1 or (allowed and not allowed&blocks):return q,None,None,0,0
        allowed=blocks
    options=[]
    for gap,r,o,k in matches(bytes(sorted(q[::2]))):
        if gap>=2 and len(options)>20:break
        M=table(r,o)
        for source,t,name in d.BOOK[k]:
            b=M[t[-1][0]]
            if b<0 or b in q or (allowed and b not in allowed):continue
            overlap=sum(M[w]>=0 and M[w]in q[1::2]for w in source[1::2])
            options.append(((gap,-overlap,t[-1][1],len(t)),r,o,t,source,name))
    attempts=ticks=0;seen=set()
    for rank,r,o,t,src,name in sorted(options,key=lambda v:v[0])[:36]:
        a=encode(t,table(r,o));k=a.tobytes()
        if k in seen:continue
        seen.add(k);attempts+=1
        result=cpp()(q,len(q),(C.c_int*len(a)).from_buffer(a),len(a),700)
        if not result:continue
        steps,migrated,switched,arr=json.loads(result);ticks+=steps
        if arr:
            try:verified(q,arr)
            except ValueError:continue
            return q,arr,f'{name}/{src.hex()}/{r}/{o}/reordered-{switched}',attempts,ticks
        if ticks>2200 or attempts>=12:break
    return q,None,None,attempts,ticks

def main(n):
    gc.disable();st=time.monotonic()
    d.PINMASKS=locks();d.originals=original()
    paths=sorted(OUT.glob('pass-*.json.gz'))
    passes=[read(p)for p in paths]
    targets={bytes.fromhex(h)for rows in passes for h,t,_ in rows if not t}
    cache=D/'catalogue.json.gz'
    d.BOOK={bytes.fromhex(k):[(bytes.fromhex(q),t,name)for q,t,name in v]for k,v in read(cache).items()}
    skip={bytes.fromhex(h)for h,t,_ in read(D/'results.json.gz')}
    jobs=sorted(targets-skip,key=lambda q:(len(q),q))
    print('jobs',len(jobs),flush=True)
    results=[];stats=[]
    with mp.get_context('fork').Pool(n)as pool:
        for i,(q,t,src,num,ticks)in enumerate(pool.imap_unordered(flex,jobs),1):
            stats.append([q.hex(),num,ticks])
            if t:
                print('WIN',seq(q),cell(t[-1][0]),src,flush=True)
                results.append([q.hex(),t,src]);dump(D/'flex.json.gz',results)
            if i%100==0 or i==len(jobs):
                print(i,len(results),sum(v[1]for v in stats),sum(v[2]for v in stats),round(time.monotonic()-st,2),flush=True)
                dump(D/'flex_audit.json.gz',stats)
    dump(D/'flex.json.gz',results)
if __name__=='__main__':main(int(sys.argv[1]))
