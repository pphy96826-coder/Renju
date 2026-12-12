from probes import *
from validate import check

def solveone(q):
    h,t,c=sample((q,0))
    if t:return h,t,c
    h,t,z=sample((q,1));c+=z
    if t:return h,t,c
    for b in pos('I8 I10 J10'):
        if b in q:continue
        t,s=solve(q,b,25,1450000,3,5)
        c+=s['ticks']
        if t:return h,t,c
    return h,None,c

def runall(line,name):
    a=p(line);q0=a[:-1]
    existing={}
    for nm in ('probe-verified','locked-win'):
        for h,t,c,*_ in read(D/(nm+'.json.gz')):
            if type(c)is dict:c=c['ticks']
            q=bytes.fromhex(h)
            if q.startswith(a)and len(q)==len(a)+1 and t:existing[q]=[h,t,c]
    jobs=[a+bytes([w])for w in range(225)if (reply_mask(a)>>w)&1 and a+bytes([w])not in existing]
    t0=time.monotonic();print('new',len(jobs),'existing',len(existing),'total',len(jobs)+len(existing),flush=True)
    with mp.get_context('fork').Pool(3)as pool:
        for i,z in enumerate(pool.imap_unordered(solveone,jobs),1):
            q=bytes.fromhex(z[0]);existing[q]=z
            if not z[1]:print('pending',seq(q),flush=True)
            if i%40==0:print('done',i,round(time.monotonic()-t0,1),flush=True)
    dump(D/(name+'.json.gz'),[existing[q]for q in sorted(existing)])
    print('complete',len(existing),sum(bool(z[1])for z in existing.values()),round(time.monotonic()-t0,1),flush=True)
if __name__=='__main__':runall(sys.argv[1],sys.argv[2])
