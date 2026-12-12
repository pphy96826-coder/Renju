"""Seven active openings only. Candidate migration cannot certify an edge: replay on the actual board is compulsory."""
import sys,gc,ctypes as C
from pathlib import Path
from functools import lru_cache
from array import array
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from seven import *
from kill.api import _library
from pincheck import Inspector,locks,board as BW
V75=HERE.parent/'v75/results'
V76=HERE.parent/'v76/results'

def donors(passes):
    for d in passes:
        for h,t,_ in d:
            if t: yield 'pass',bytes.fromhex(h),t
    for name in ('sweep','deep','paired','pilot'):
        for row in read(V75/(name+'.json.gz'))['results']:
            for tok in ([row[2]]if name=='pilot' else row[2]):
                if tok:yield name,bytes.fromhex(tok['p']),tok['nodes']
    for name in ('trial','wave','last'):
        for j,w,t,*rest in read(V76/(name+'.json.gz')):
            if isinstance(t,dict) and t.get('nodes'):yield name,bytes.fromhex(t['p']),t['nodes']
    for name in ('proof76','cert','patch1','patch2','patch3'):
        raw=read(V76/(name+'.json.gz'))
        for h,t,*_ in raw['proofs']if isinstance(raw,dict) else raw:
            if t and isinstance(t,list):yield name,bytes.fromhex(h),t
    for name in ('matrix','matrix2'):
        for a,b,c,t,_ in read(V76/(name+'.json.gz')):
            if t:yield name,bytes((112,64,128,a,b,c)),t
    for name in ('layer1','layer2'):
        for h,rows in read(V76/(name+'.json.gz')).items():
            for w,t,*_ in rows:
                if t:yield name,bytes.fromhex(h)+bytes((w,)),t

def build(passes):
    entries=defaultdict(dict);count=Counter()
    for name,q,t in donors(passes):
        if len(q)%2 or len(q)<6 or not isinstance(t,list) or not isinstance(t[-1],list):continue
        k=bytes(sorted(q[::2]))
        count[name]+=1
        h=hashlib.blake2s(repr(t).encode(),digest_size=12).digest()
        if h not in entries[k]:entries[k][h]=(q,t,name)
    print('donors',count,'shapes',len(entries),'strategies',sum(map(len,entries.values())),flush=True)
    return {k:list(v.values())for k,v in entries.items()}

def turn(r,x,y):
    if r&1:x,y=y,x
    return -x if r&2 else x,-y if r&4 else y
@lru_cache(None)
def table(r,o):
    a=[]
    for i in range(225):
        x,y=turn(r,i%15-7,i//15-7)
        x+=o%15;y+=o//15
        a.append(y*15+x if 0<=x<15 and 0<=y<15 else -1)
    return a

@lru_cache(1024)
def matches(blacks):
    ans=[]
    n=len(blacks)
    for o in blacks:
        for r in range(8):
            inv=[]
            for i in blacks:
                if i==o:continue
                x,y=i%15-o%15,i//15-o//15
                if r&2:x=-x
                if r&4:y=-y
                if r&1:x,y=y,x
                if -7<=x<=7 and -7<=y<=7:inv.append((y+7)*15+7+x)
            for m in sorted({n,n-1,3},reverse=True):
                if m<3 or m-1>len(inv):continue
                for c in itertools.combinations(inv,m-1):
                    k=bytes(sorted((*c,112)))
                    if k in BOOK:ans.append((n-m,r,o,k))
    return sorted(ans)

def move(t,M,q):
    # A translated exception outside the board or already occupied cannot be reached.
    new=[];ids={};busy=set(q)
    def row(i):
        if i in ids:return ids[i]
        b,d,f,*a=t[i];b=M[b]
        if b<0 or b in busy:raise ValueError()
        if f>=0:
            f=M[f]
            if f<0 or f in busy:raise ValueError()
            c=row(a[0]);v=[b,2+new[c][1],f,c]
        elif f==-3:
            g=row(a[0]);pairs=sorted((M[w],j)for w,j in zip(a[1::2],a[2::2])if M[w]>=0 and M[w]not in busy)
            v=[b,2+new[g][1],-3,g]
            for w,j in pairs:
                c=row(j);v[1]=max(v[1],2+new[c][1]);v.extend([w,c])
        else:v=[b,d,f]
        ids[i]=len(new);new.append(v)
        return ids[i]
    try:row(len(t)-1)
    except ValueError:return
    return new

def verified(q,t):
    lock=PINS.get(colored(q),-1)
    verify(q,token(q,t),19,lock)
    Inspector(PINMASKS).walk(*BW(q),t,len(t)-1,'v77 donor')

def attempt(q):
    st=time.monotonic()
    bs=originals[q];pin=PINS.get(colored(q),-1)
    B,W=BW(q)
    threat=completions(W,B,False)
    must={pin}if pin>=0 else set(bs)
    if threat and not completions(B,W):
        blocks=set(bits(threat))
        if len(blocks)>1 or (must and not must&blocks):return q,None,None,0,0,0,[]
        must=blocks
    opts=[];counts=Counter();seen=set()
    for gap,r,o,k in matches(bytes(sorted(q[::2]))):
        if gap>=2 and len(opts)>100:break
        M=table(r,o)
        for source,t,name in BOOK[k]:
            b,d=t[-1][:2];b=M[b]
            if b<0 or b in q or (must and b not in must)or d>35-len(q):continue
            match=sum(M[w]>=0 and M[w]in q[1::2]for w in source[1::2])
            counts[b]+=1+match*match
            rank=(gap,-match,len(t),d,b,r,o)
            opts.append((rank,source,t,name))
    attempts=0
    cn=(C.c_uint64*6)();lib=_library()
    hints=[b for b,c in counts.most_common(4)]
    for (_,_,_,_,b,r,o),src,rows,name in sorted(opts,key=lambda a:a[0])[:1200]:
        t=move(rows,table(r,o),q)
        if not t:continue
        a=array('i')
        for row in t:a.append(len(row));a.extend(row)
        h=a.tobytes()
        if h in seen:continue
        seen.add(h)
        data=(C.c_int*len(a)).from_buffer(a)
        attempts+=1
        if lib.replay75(q,len(q),19,pin,data,len(data),cn):
            try:verified(q,t)
            except ValueError:continue
            return q,t,f'{name}/{src.hex()}/{r}/{o}',len(opts),attempts,time.monotonic()-st,hints
        if attempts>=100:break
    return q,None,None,len(opts),attempts,time.monotonic()-st,hints

def rounds(n,tags,include_prev):
    global BOOK,originals,PINMASKS
    st=time.monotonic()
    gc.disable()
    originals=original();PINMASKS=locks()
    ps={g:read(OUT/f'pass-{g}.json.gz')for g in TAG if (OUT/f'pass-{g}.json.gz').exists()}
    cache=D/'catalogue.json.gz'
    order=('G9','H9','H10','H11','G11','F10','G10')
    BOOK=build([ps[g]for g in order if g in ps])
    dump(cache,{k.hex():[(q.hex(),t,name)for q,t,name in v]for k,v in BOOK.items()})
    todo={bytes.fromhex(h)for g,d in ps.items()if g in tags for h,t,_ in d if not t}
    if include_prev:todo|={q for q,bs in originals.items()if bs and group(q)in tags and len(q)>4 and colored(q)not in PINS}
    print('todo',len(todo),Counter(map(group,todo)),round(time.monotonic()-st,2),flush=True)
    dst=D/'results.json.gz';audit=D/'attempts.json.gz'
    found={};trace={}
    pending=sorted((q for q in todo if q.hex()not in found),key=lambda q:(bool(originals[q]),-len(q),q))
    with mp.get_context('fork').Pool(n)as pool:
        for i,(q,t,src,total,tests,dt,hints)in enumerate(pool.imap_unordered(attempt,pending),1):
            trace[q.hex()]=[q.hex(),bool(originals[q]),total,tests,round(dt,4),hints]
            if t:
                print('WIN',seq(q),cell(t[-1][0]),src,flush=True)
                found[q.hex()]=[q.hex(),t,src]
                dump(dst,sorted(found.values()))
            if i%50==0 or i==len(pending):
                print(i,'of',len(pending),'found',len(found),'tests',sum(v[3]for v in trace.values()),round(time.monotonic()-st,2),flush=True)
                dump(audit,sorted(trace.values()))
    dump(dst,sorted(found.values()))
    print('summary',len(found),'of',len(trace),'by branch',Counter(group(bytes.fromhex(k))for k in found))
if __name__=='__main__':rounds(int(sys.argv[1]),sys.argv[3:] or TAG,int(sys.argv[2]))
