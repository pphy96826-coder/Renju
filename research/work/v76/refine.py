from extend import *
from fast import quiet
from rules76 import key,BASE
def guess(args):
    q,b,d,cap,s=args
    if b<0:t,c=raw(q,d,cap,s)
    else:
        z=quiet._library().prepare76(q,len(q),d,cap,b,s)
        if not z:return q.hex(),None,0
        obj=json.loads(z)
        t=obj.get('nodes');c=obj['stats']['ticks']
    return q.hex(),t,c
def refine(qs,n,name,size=1):
    found={};stats=Counter()
    start=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        jobs=[]
        for q in qs:
            jobs.extend((q,-1,d,850000*size,s)for d,s in [(17,10),(19,14)])
            for b in defense(q,4):
                jobs.extend((q,b,19,3200000*size,s)for s in (8,10))
        for h,t,c in pool.imap_unordered(guess,jobs):
            stats.update(ticks=c,attempts=1)
            if t and (h not in found or t[-1][1]<found[h][-1][1]):found[h]=t
    left=[q for q in qs if q.hex()not in found]
    print(name,len(qs),len(found),dict(stats),time.monotonic()-start,flush=True)
    for q in left[:50]:print('resid',seq(q[3:]),seq(defense(q,4)))
    write(OUT/(name+'.json.gz'),[[h,t]for h,t in found.items()])
    return left
def focus():
    qs=['C13 H7 D12 F10','E9 H7 E8 E10','F11 H7 H11 G11','E9 H7 E7 E10','G11 H7 I11 F11','G11 H7 I11 H11','E9 H7 E7 E8','E10 H7 E9 E8','C11 H7 F11 D11']
    draw=union(['layer1'])
    small=sorted({BASE+pos(x)+bytes([w])for x in qs for w in draw[BASE+pos(x)]})
    return small
if __name__=='__main__':
    n=int(sys.argv[1]);small=focus()
    left=refine(small,n,'patch1')
    q2={q:defense(q,3) for q in left}
    for x in ('F11 G7 C11','G13 I9 H14','G11 G7 D11','I11 G7 H11','H11 G7 I11'):
        q=BASE+pos(x);q2[q]=defense(q,3)
    expand(q2,n,'layer2',110000)
