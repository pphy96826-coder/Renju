from speed import *
from reference import completions,judge,OK,FIVE,LINES
from itertools import chain
def missing(outset=None):
    ok=known(['trial','wave','speed','last']) if outset is None else outset
    return [E[j][0]+bytes([w]) for j,w in holes() if (j,w)not in ok and j!=39504]
def basics(p):
    B=mask(p[::2]);W=mask(p[1::2])
    return B,W
def choices(q,n=10):
    B,W=basics(q)
    must=completions(W,B,False)
    if must:return list(bits(must))if must.bit_count()==1 else []
    weights=Counter();foes=Counter()
    for l,_ in LINES:
        b=(l&B).bit_count();w=(l&W).bit_count()
        if not w and b:
            for v in bits(l&~B):weights[v]+=[0,2,14,5000,20000][b]
        if not b and w>1:
            for v in bits(l&~W):foes[v]+=5 if w==2 else 120
    picks=[b for b in sorted(set(weights)|set(foes),key=lambda b:(-weights[b]-foes[b],b)) if judge(B,W,b)[0] in (OK,FIVE)]
    return picks[:n]
def danger(p):
    B,W=basics(p)
    sc=Counter()
    for l,_ in LINES:
        b=(l&B).bit_count();w=(l&W).bit_count()
        if b*w:continue
        if b+w>=2:
            for v in bits(l&~(B|W)):sc[v]+= 60 if w>=3 else 11 if w==2 else 4 if b>=3 else 1
    return sorted(bits(ALL&~(B|W)),key=lambda v:(-sc[v],v))
def raw(p,d=19,cap=100000,strat=11,lock=-1):
    r=fast._library().solve76(p,len(p),d,cap,lock,strat)
    if not r:return None,0
    z=json.loads(r)
    return z.get('nodes'),z['stats']['ticks']
def probe(t):
    q,b,ws,d,cap,s=t
    a=q+bytes([b]);res=[];use=0
    for w in ws:
        r,c=raw(a+bytes([w]),d,cap,s)
        res.append([w,r[-1][1] if r else 0,c]);use+=c
    return q.hex(),b,res
def sample(a):
    B,W=basics(a)
    cuts=completions(B,W)
    if cuts:return list(bits(cuts))
    cand=danger(a)
    return list(dict.fromkeys(cand[:10]+[i for i in (0,224) if i not in a]))
def batch(moves,n,name,d=19,cap=85000,s=11,cells_fn=sample,chunk=5):
    jobs=[];tail=defaultdict(lambda:defaultdict(list));total=0
    for q,bs in moves.items():
        for b in bs:
            a=q+bytes([b]);ws=cells_fn(a)
            for i in range(0,len(ws),chunk):jobs.append((q,b,ws[i:i+chunk],d,cap,s))
    t=time.monotonic()
    with mp.get_context('fork').Pool(n)as pool:
        for i,(q,b,out) in enumerate(pool.imap_unordered(probe,jobs),1):
            tail[q][str(b)].extend(out);total+=len(out)
            if i%1500==0:print('probe',i,len(jobs),total,time.monotonic()-t,flush=True)
    print('done',name,total,len(tail),time.monotonic()-t,flush=True)
    write(OUT/(name+'.json.gz'),tail)
def show(name):
    for path,m in sorted(read(OUT/(name+'.json.gz')).items(),key=lambda x:(len(x[0]),x[0])):
        ranked=sorted(m,key=lambda b:(sum(not v for w,v,c in m[b]),-len(m[b])))
        print(seq(bytes.fromhex(path)),', '.join(cells(int(b))+'='+str(sum(not v for w,v,c in m[b]))+'/'+str(len(m[b])) for b in ranked[:6]))
if __name__=='__main__':
    n=int(sys.argv[1])
    base=pos('H8 E11 I7')
    moves={base+bytes([w]):pos('G7 I8 H7 I9 J8 H9 G8 H6 I6 J7 J9')for w in pos('A15 G9 K5 J6 F10 J10 E10 G11 H10')}
    for w in pos('A15 G9 K5 J6 F10 J10 E10 G11 H10'):
        q=base+bytes([w]);moves[q]=[b for b in moves[q] if b not in q]
        if w!=cell('J6'):
            for u in pos('G9 K5'):
                if u!=w:
                    a=q+bytes([cell('J6'),u])
                    moves[a]=choices(a,8)
    for q in missing():moves[q]=choices(q,5)
    batch(moves,n,'probe')
