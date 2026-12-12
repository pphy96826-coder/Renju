"""Arrange the reviewed strategy in display orientation and export 222 example games."""
from verify76 import *
from functools import lru_cache
import csv,base64,gc
gc.disable()
out=HERE.parents[1]/'outputs'
rows=[];ids={};proof={}
def intern(v):
    v=tuple(v)
    if v not in ids:
        ids[v]=len(rows)
        rows.append(v)
    return ids[v]
def emit(q):
    k=canon(q)
    p,t=proof[k]
    path=p if t else p[:-1]
    direct=set(q[0::2])==set(path[0::2]) and set(q[1::2])==set(path[1::2])
    return oriented(k,direct)
@lru_cache(maxsize=None)
def oriented(k,direct):
    p,t=proof[k]
    transform=(lambda x:x) if direct else reflect
    if t is None:return upper(bytes(map(transform,p)))
    indexes=[]
    for b,d,f,*tail in t:
        if f>=0:v=[transform(b),d,transform(f),indexes[tail[0]]]
        elif f==-3:
            v=[transform(b),d,-3,indexes[tail[0]]]
            for w,i in zip(tail[1::2],tail[2::2]):v.extend((transform(w),indexes[i]))
        else:v=[transform(b),d,f]
        indexes.append(intern(v))
    return indexes[-1]
def upper(a):
    m,ends=parent(a)
    b=a[-1]
    if ends.bit_count()>1:return intern([b,3,-1])
    if ends:
        w=ends.bit_length()-1
        idx=emit(a+bytes([w]))
        return intern([b,rows[idx][1]+2,w,idx])
    pairs=[];hh=0
    for w in bits(m):
        idx=emit(a+bytes([w]))
        hh=max(hh,rows[idx][1])
        pairs.extend([w,idx])
    return intern([b,hh+2,-4,*pairs])
def choices(p,idx):
    b,d,f,*r=rows[idx]
    if f==-2:return []
    if f==-1:
        B=sum(1<<x for x in p[::2]);W=sum(1<<x for x in p[1::2])
        a,c,*_=bits(completions(B,W))
        return [(a,intern([c,1,-2]))]
    if f>=0:return [(f,r[0])]
    if f==-4:return list(zip(r[0::2],r[1::2]))
    special=dict(zip(r[1::2],r[2::2]))
    return [(w,special.get(w,r[0]))for w in range(225)if w not in p]
def longest(p,idx):
    options=choices(p,idx)
    if not options:return p
    opts=sorted(options,key=lambda x:(-rows[x[1]][1],abs(x[0]%15-7)+abs(x[0]//15-7),x[0]))
    best=p
    for w,z in opts:
        if len(p)+1+rows[z][1]<=len(best):break
        v=longest(p+bytes([w,rows[z][0]]),z)
        if len(v)>len(best):best=v
    return best
def validate_path(p):
    B=W=0
    need(len(p)<=35 and len(set(p))==len(p) and p.startswith(PREFIX),'bad path')
    for i,b in enumerate(p):
        if i%2:
            W|=1<<b
            need(not any(z&W==z for z,_ in FIVE_AT[b]),'white win')
        else:
            need((i==0 or any(near(b,c)for c in p[:i]))and judge(B,W,b)[0]==(FIVE if i+1==len(p)else OK),'black move')
            B|=1<<b
def run():
    raw=(DATA/'proof76.json.gz').read_bytes()
    verified=json.loads((DATA/'verified.json').read_bytes())
    review=json.loads((DATA/'cross.json').read_bytes())
    need(hashlib.sha256(raw).hexdigest()==verified['sha256']==review['sha256'],'unreviewed')
    for h,t,tag in json.loads(gzip.decompress(raw))['proofs']:
        p=bytes.fromhex(h);proof[canon(p if t else p[:-1])]=(p,t)
    root=upper(PREFIX)
    lines=[]
    for w,idx in choices(PREFIX,root):
        p=longest(PREFIX+bytes([w,rows[idx][0]]),idx)
        validate_path(p)
        lines.append((w,rows[idx][0],rows[idx][1]+4,p))
    lines.sort(key=lambda x:(-len(x[3]),x[0]))
    need(len(lines)==222 and len(lines[0][-1])==verified['absolute_bound'],'wrong longest')
    print('longest',seq(lines[0][-1]))
    print('B5',Counter(coord(b)for w,b,d,p in lines))
    print('dist',Counter(len(p)for w,b,d,p in lines),'diff',sum(d!=len(p)for w,b,d,p in lines))
    with (out/'Lines-v76.csv').open('w',encoding='utf-8-sig',newline='')as f:
        wr=csv.writer(f);wr.writerow(['白四','黑五','本策略手数上界','示例总手数','实际棋序'])
        for w,b,d,p in lines:wr.writerow([coord(w),coord(b),d,len(p),seq(p)])
    blob=json.dumps(dict(rows=rows,root=root,line=list(lines[0][-1])),separators=(',',':')).encode()
    enc=base64.b64encode(gzip.compress(blob,compresslevel=6,mtime=0)).decode()
    print('viewer',len(rows),len(enc),root)
    page=HERE/'tree.html'
    if page.exists():(out/'Tree-v76.html').write_text(page.read_text().replace('__PAYLOAD__',enc))
if __name__=='__main__':run()
