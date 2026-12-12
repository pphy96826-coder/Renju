from three import *
from kill.api import _digest,FORMAT
def rawtry(t):
    j,w,b,x,n=t
    p=E[j][0]+bytes([w,b,x]);exp=0
    for d,cap,s in [(17,48000,9),(19,n,13)]:
        z=json.loads(fast._library().solve76(p,len(p),d,cap,-1,s));exp+=z['stats']['ticks']
        if z.get('nodes'):
            rows=z['nodes']
            token=dict(format=FORMAT,p=p.hex(),b=rows[-1][0],d=rows[-1][1],nodes=rows)
            token['sha256']=_digest(token)
            return j,w,b,x,token,exp
    return j,w,b,x,None,exp
def solve3(n,cap):
    items=read(ROOT/'three.json.gz')
    jobs=[]
    for j,w,b,t,h,s in items:
        if not t:continue
        jobs.extend((j,w,b,x,cap)for x in bits(int(h,16)))
    out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(rawtry,jobs):
            j,w,b,x,t,cost=r
            if not t:print('unresolved',j,cells(w),cells(b),cells(x),cost,flush=True)
            out.append(r)
    write(ROOT/'trials3.json.gz',out)
    for j,w,b,t,h,s in items:
        if not t:continue
        m=int(h,16)
        for jj,ww,bb,x,tok,cost in out:
            if (j,w,b)==(jj,ww,bb) and tok:m^=1<<x
        print('result',j,cells(w),cells(b),seq(bits(m)),flush=True)
if __name__=='__main__':solve3(int(sys.argv[1]),int(sys.argv[2]))
