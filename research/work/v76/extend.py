from matrix2 import *
from reference import FIVE_AT
def defense(q,num=4):
    B,W=basics(q)
    ct=completions(W,B,False)
    if ct:return list(bits(ct))if ct.bit_count()==1 else []
    danger=defaultdict(set)
    for l,_ in LINES:
        if B&l or (l&W).bit_count()!=3:continue
        a,b=bits(l&~W)
        danger[a].add(b);danger[b].add(a)
    must=ALL
    for w,v in danger.items():
        if len(v)>=2:must&=mask([w,*v]) if len(v)==2 else 1<<w
    if must==ALL:return choices(q,num)
    return [b for b in choices(q,225) if (1<<b)&must or completions(B|(1<<b),W)]
def horizon(a):
    B,W=basics(a)
    if any(l&B==l and not B&ends for l,ends in FIVE_AT[a[-1]]):return []
    if completions(W,B,False):return None
    ends=completions(B,W)
    if ends:return list(bits(ends))if ends.bit_count()==1 else []
    return list(bits(ALL&~(B|W)))
def do(t):
    a,ws,cap,d,s=t
    out=[]
    for w in ws:
        q=a+bytes([w])
        r,ticks=raw(q,d,cap,s)
        if not r and ticks>cap:
            r,c=raw(q,19,cap*4,13)
            ticks+=c
        out.append([w,r,ticks])
    return a.hex(),out
def expand(moves,n,name,cap=80000,d=17,s=9):
    jobs=[];tail=defaultdict(list);good=Counter();tot=0
    for q,bs in moves.items():
        for b in bs:
            a=q+bytes([b]);ws=horizon(a)
            if ws is None:continue
            tail[a.hex()]=[]
            for i in range(0,len(ws),6):jobs.append((a,ws[i:i+6],cap,d,s))
    t=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        for i,(a,out) in enumerate(pool.imap_unordered(do,jobs),1):
            tail[a].extend(out);tot+=len(out)
            good.update(ticks=sum(c for w,r,c in out),yes=sum(bool(r)for w,r,c in out))
            if i%1200==0:print('extend',i,len(jobs),tot,dict(good),round(time.monotonic()-t,2),flush=True)
    print('expanded',name,tot,len(tail),dict(good),time.monotonic()-t,flush=True)
    write(OUT/(name+'.json.gz'),tail)
def unresolved():
    bad=[]
    for a,b,c,t,s in read(OUT/'matrix.json.gz'):
        if t:continue
        q=action(a,b,c)
        v=defense(q)
        if v and len(v)<=4:bad.append(q)
    return bad
def union(names):
    x={}
    for f in names:
        doc=read(OUT/(f+'.json.gz'))
        for h,kids in doc.items():
            a=bytes.fromhex(h); x[a]=[w for w,t,c in kids if not t]
    return x
def report(name):
    a=union([name])
    print(Counter(map(len,a.values())))
    r=defaultdict(list)
    for p,ws in a.items():r[p[:-1]].append((len(ws),p[-1],ws))
    for q,opts in sorted(r.items()):
        win,b,remain=min(opts)
        if win:print(seq(q[3:]),', '.join(cells(m)+'('+str(n)+') '+seq(w[:3])for n,m,w in sorted(opts)[:3]))
if __name__=='__main__':
    jobs={q:defense(q)for q in unresolved()}
    expand(jobs,int(sys.argv[1]),'layer1')
