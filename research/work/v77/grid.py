"""Cross-opening coverage for the H8 I7 H7 triangle. Immutable 35-move profile."""
from pathlib import Path
import sys,itertools,time,os,json,gzip,hashlib,multiprocessing as mp
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
OUT=HERE/'results'
V=HERE.parent/'v76'
sys.path.insert(0,str(V))
import fast
from kill.api import verify,_digest,FORMAT
def pt(s):return ord(s[0])-65+(15-int(s[1:]))*15
def cell(x):return chr(65+x%15)+str(15-x//15)
def seq(p):return ' '.join(map(cell,p))
def dump(path,d):
    blob=json.dumps(d,separators=(',',':')).encode()
    if path.suffix=='.gz':blob=gzip.compress(blob,3,mtime=0)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.part');tmp.write_bytes(blob);tmp.replace(path)
def read(path):
    b=path.read_bytes()
    return json.loads(gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b)
def need(cond,why):
    if not cond:raise ValueError(why)
def norm(w,x):
    if w==pt('H9'):return 15*(x%15)+14-x//15
    if w==pt('G9'):return 15*(x//15)+14-x%15
    return x
def back(w,x):
    if w==pt('H9'):return 15*(14-x%15)+x//15
    return norm(w,x)
REP=[15*(7-r)+7-i for r in range(1,8) for i in range(r+1)]
B=[pt(x)for x in ['H8','I7','H7']]
FREE=[w for w in range(225)if w not in B]
NORMAL={norm(w,w):w for w in REP}
need(len(NORMAL)==35 and set(NORMAL)<=set(FREE),'root profile')
def board(v,a,b):return bytes((B[0],v,B[1],a,B[2],b))
def direct(p):
    n=0
    for d,b,s in ((17,58000,9),(19,260000,12)):
        raw=fast._library().solve76(p,len(p),d,b,-1,s)
        need(raw,'illegal search')
        z=json.loads(raw);n+=z['stats']['ticks']
        if z.get('nodes'):return z['nodes'],n
    return None,n
def token(p,t):
    v=dict(format=FORMAT,p=p.hex(),b=t[-1][0],d=t[-1][1],nodes=t)
    v['sha256']=_digest(v);return v
def chunk(todo):
    res=[];count=0
    for v,a,b in todo:
        t,c=direct(board(v,a,b));count+=c
        res.append([v,a,b,t])
    return res,count
def groups():
    # A triple belongs to the earliest of its eligible second moves.
    order=[pt('E11')]+[x for x in NORMAL if x!=pt('E11')]
    excluded=set()
    for v in order:
        excluded.add(v)
        yield v,[(v,a,b)for a,b in itertools.combinations([x for x in FREE if x not in excluded],2)]
def search(n):
    start=time.monotonic();done=0
    with mp.get_context('fork').Pool(n)as pool:
        for v,items in groups():
            startrow=time.monotonic()
            out=OUT/('g'+cell(NORMAL[v])+'.json.gz')
            if out.exists():done+=len(items);continue
            if v==pt('E11'):
                saved=read(V/'results/matrix.json.gz')
                rows=[[v,a,b,t]for a,h,b,t,c in saved];ticks=sum(z[4]for z in saved)
            else:
                rows=[];ticks=0
                jobs=[items[i:i+6]for i in range(0,len(items),6)]
                for r,c in pool.imap_unordered(chunk,jobs):
                    rows.extend(r);ticks+=c
            done+=len(rows)
            need(len(rows)==len(items),'wrong batch')
            dump(out,dict(w=cell(NORMAL[v]),v=v,ticks=ticks,rows=rows))
            print(cell(NORMAL[v]),len(rows),sum(not x[3]for x in rows),ticks,round(time.monotonic()-startrow,2),done,round(time.monotonic()-start,2),flush=True)
    need(done==726495,'incomplete')
if __name__=='__main__':search(int(sys.argv[1]))
