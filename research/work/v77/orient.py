from seven import *
from functools import lru_cache
import gc
gc.disable()
def d8(k,x):
    a,b=x%15,x//15
    if k&1:a,b=b,a
    if k&2:a=14-a
    if k&4:b=14-b
    return 15*b+a
T=[bytes([d8(k,x) for x in range(225)]+list(range(225,256)))for k in range(8)]
INV=[next(i for i in range(8)if T[k].translate(T[i])==T[0])for k in range(8)]
def move_tree(nodes,k):
    if not k:return nodes
    m=T[k];out=[]
    for b,d,f,*a in nodes:
        r=[m[b],d,m[f]if f>=0 else f]
        if f==-3:
            r.append(a[0])
            for w,i in sorted((m[w],i)for w,i in zip(a[1::2],a[2::2])):r.extend([w,i])
        else:r.extend(a)
        out.append(r)
    return out
def canon(q):
    return min((colored(q.translate(m)),i)for i,m in enumerate(T))
@lru_cache(4000)
def normB(blacks):
    return next((i for i,m in enumerate(T) if set(blacks.translate(m))==set(B)),None)
def projection(p):
    k=normB(bytes(sorted(p[::2])))
    if k is not None:return bytes(sorted(p[1::2].translate(T[k]))),k
def relevant():
    return set(pt(v) for v in TAG)
def priorDict():
    return {colored(bytes.fromhex(p)):int(m,16)for p,m,d in read(HERE.parent/'v75/results/frontier.json.gz')['nodes'].values()}
OLD=priorDict()
@lru_cache(200000)
def reply_mask(a):
    q,b=a[:-1],a[-1]
    B,W=mask(q[::2]),mask(q[1::2])
    pin=PINS.get(colored(q),-1)
    if (pin!=-1 and pin!=b) or b in q or len(a)>35 or not (area(q)>>b)&1:return None
    st=judge(B,W,b)[0]
    if st==FIVE:return 0
    if st!=OK or len(a)>33:return None
    B|=1<<b
    if completions(W,B,False):return None
    m=ALL&~(B|W);f=completions(B,W)
    if f:m=f if f.bit_count()==1 else 0
    m&=OLD.get(colored(a),ALL)
    return m
def gate(q,count=4):
    pin=PINS.get(colored(q),-1)
    if pin>=0:return [pin]
    B=mask(q[::2]);W=mask(q[1::2])
    f=completions(B,W)
    if f:return list(bits(f))
    ct=completions(W,B,False)
    if ct:return list(bits(ct)) if ct.bit_count()==1 else []
    danger=defaultdict(set);score=Counter()
    for l,_ in LINES:
        b,w=(l&B).bit_count(),(l&W).bit_count()
        if not b and w==3:
            i,j=bits(l&~W)
            danger[i].add(j);danger[j].add(i)
        if not b and w>=2 or b and not w:
            for v in bits(l&~(W|B)):score[v]+=([0,2,16,4000,5000][b]if b else 6 if w==2 else 90)
    must=ALL
    for w,v in danger.items():
        if len(v)>=2:must&=mask([w,*v])if len(v)==2 else 1<<w
    out=[]
    for b in sorted(score,key=lambda x:(-score[x],x)):
        if not ((1<<b)&must or completions(B|(1<<b),W)):continue
        if judge(B,W,b)[0]==OK:out.append(b)
        if len(out)>=count and must==ALL:break
    return out
PRIMARY={'H9':'I8','G9':'H7','H10':'H7','G10':'I7','G11':'H9','F10':'I7','H11':'G7'}
def main_actions():
    selected=original()
    for g,p in ROOTS.items():
        for w in range(225):
            if w in p:continue
            q=p+bytes([w]);bs=selected[q]
            if bs:continue
            b=pt(PRIMARY[g])
            if b in q:continue
            yield q+bytes([b])
def do(t):
    q=t
    lock=PINS.get(colored(q),-1)
    if lock<0:r,c=direct(q)
    else:r,c=query(q,19,250000,11,lock)
    return [q.hex(),r,c]
def prepare(n):
    start=time.monotonic()
    opts=list(main_actions());target={};simple={};matrix={};orig=Counter()
    for p in opts:
        for w in bits(reply_mask(p)):
            q=p+bytes([w]);orig[group(q)]+=1
            if (v:=projection(q)):
                target.setdefault(v[0],q)
            else:
                k,s=canon(q)
                simple.setdefault(k,q)
    print('WANTED',len(opts),len(target),len(simple),dict(orig),time.monotonic()-start,flush=True)
    for path in sorted(OUT.glob('g*.json.gz')):
        d=read(path)
        if 'rows' not in d:continue
        for v,a,c,t in d['rows']:
            u=bytes(sorted((v,a,c)))
            if u not in target:continue
            q=target.pop(u);k=projection(q)[1]
            matrix[q.hex()]=move_tree(t,INV[k])if t else None
    dump(OUT/'triangle.json.gz',matrix)
    print('ALREADY',len(matrix),len(target),time.monotonic()-start,flush=True)
    with mp.get_context('fork').Pool(n)as pool:
        for name,options in [('newtriangle',list(target.values())),('broad',list(simple.values()))]:
            out=[]
            for x in pool.imap_unordered(do,options,chunksize=4):
                out.append(x)
                if len(out)%8000==0:print('todo',name,len(out),sum(bool(v[1])for v in out),round(time.monotonic()-start,2),flush=True)
            dump(OUT/(name+'.json.gz'),out)
            print('done',name,len(out),sum(bool(v[1])for v in out),time.monotonic()-start,flush=True)
if __name__=='__main__':prepare(int(sys.argv[1]))
