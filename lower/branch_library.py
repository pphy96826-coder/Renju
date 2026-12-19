"""Build a read-only mapping of complete positive continuations from split searches.
Rebind the real opening and replay every addition. Quality hints do not filter Black.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from collections import Counter
import argparse,json,gzip,threading,time,struct,os,shutil
from bank import canonical
from defense import digest,header,raw,need,atomic,Replay,parsed
from join33 import img
from queue33 import rows

def normalize(buf,t):
    v,end,h,b=header(buf)
    need(v==b'H35c'and end==t and len(h)%2==0,'invalid library item')
    if b[:1]==b'\xfa':
        need(len(b)>2 and b[1]<8,'invalid orientation')
        h=img(h,b[1]);b=b[2:]
        need(b[0]!=250,'nested orientation')
    return h,b
def parts(src):
    src=src.resolve(strict=True)
    with src.open('rb')as f:
        kind=f.read(8)
        if kind==b'H35LIB01':return [src]
        need(kind==b'H35LIST1' and f.read(1)==b'\n','unknown prior bank')
        names=f.read().decode().splitlines()
    need(names and all(names),'empty prior bank')
    paths=[(src.parent/v).resolve(strict=True)for v in names]
    need(len(set(paths))==len(paths),'duplicate bank segment')
    for path in paths:
        with path.open('rb')as g:need(g.read(8)==b'H35LIB01','not a flat bank segment')
    return paths

def present(src):
    # Scheduling metadata only. Carry the old segments unchanged. Every
    # positive result is still replayed in its entirety on the actual history.
    best={}
    for path in src:
        with path.open('rb') as f:
            need(f.read(8)==b'H35LIB01','unrecognized library')
            size=os.fstat(f.fileno()).st_size
            while f.tell()<size:
                buf=f.read(6);need(len(buf)==6,'truncated record')
                k,n,length=struct.unpack('<BBI',buf)
                need(1<=k<=18 and n%2==0 and 2<=n<=32 and f.tell()+n+length<=size,'bad library record')
                h=f.read(n)
                need(len(set(h))==n and max(h)<225,'invalid placement')
                key=canonical(h,k)
                best[key]=min(length,best.get(key,length))
                f.seek(length,1)
    return best

def pack(dirs,t,out,jobs,previous=None,segmented=False,new_only=False):
    started=time.monotonic()
    out.mkdir(parents=True,exist_ok=False)
    candidates={};summary=Counter()
    src=parts(previous) if previous else []
    if src:summary['prior_bytes']=8+sum(p.stat().st_size-8 for p in src)
    for p in dirs:
        for r in rows(p/'trials.jsonl'):
            if r.get('result')!='SAFE' or r.get('through')!=t or not r.get('verified_nodes'):continue
            q=parsed(r['head'])
            if len(q)%2==1:q+=parsed(r['reply'])
            k=(t+1-len(q))//2
            if k<4 or not r.get('body_bytes'):continue
            key=canonical(q,k)
            if key not in candidates or r['body_bytes']<candidates[key][1]['body_bytes']:
                candidates[key]=q,r
    if new_only and src:
        old=present(src)
        for key in list(candidates):
            body=candidates[key][1]['body_bytes']
            if key in old and old[key]<=body:
                summary.update(skipped=1,skipped_bytes=body)
                del candidates[key]
        print('reuse prior records',summary['skipped'],'new or shorter',len(candidates),flush=True)
    lock=threading.Lock();loc=threading.local()
    hints={}
    def read(j):
        if not hasattr(loc,'replay'):
            with lock:loc.replay=stack.enter_context(Replay())
        q,r=j
        buf=gzip.decompress(Path(r['certificate']).read_bytes())
        need(digest(buf)==r['sha256'] and header(buf)[2]==q,'wrong source')
        h,b=normalize(buf,t);k=(t-len(h)+1)//2
        proof=raw(t,h,b);cost=loc.replay.check(proof,h,t)['verified_nodes']
        return q,k,struct.pack('<BBI',k,len(h),len(b))+bytes(h)+b,cost
    with ExitStack()as stack,ThreadPoolExecutor(max_workers=jobs)as workers,(out/'front.partial').open('xb')as f:
        f.write(b'H35LIB01')
        if not segmented:
            for path in src:
                with path.open('rb')as base:
                    need(base.read(8)==b'H35LIB01','changed prior bank')
                    shutil.copyfileobj(base,f,1<<20)
        keys=sorted(candidates)
        for i in range(0,len(keys),2*jobs):
            for q,k,data,n in workers.map(read,[candidates[a]for a in keys[i:i+2*jobs]]):
                f.write(data)
                summary.update(records=1,bytes=len(data),nodes=n)
                z=canonical(q[:-1],k)
                if z not in hints or n<hints[z][0]:hints[z]=n,q,k
            print('verified',summary['records'],'of',len(keys),flush=True)
    if segmented:
        extra=out/'added.lib'
        (out/'front.partial').replace(extra)
        names=[os.path.relpath(p.resolve(strict=True),out.resolve(strict=True))for p in src+[extra]]
        need(all(not any(c in s for c in '\r\n\0')for s in names),'unsafe segment name')
        atomic(out/'front.lib',('H35LIST1\n'+''.join(s+'\n'for s in names)).encode())
        summary.update(segments=len(names),avoided_copy=sum(p.stat().st_size-8 for p in src))
    else:(out/'front.partial').replace(out/'front.lib')
    atomic(out/'positive.txt',''.join(' '.join(map(str,(k,1,q[-1],*q[:-1])))+'\n' for n,q,k in hints.values()).encode())
    summary['hints']=len(hints);summary['through']=t;summary['seconds']=round(time.monotonic()-started,3)
    atomic(out/'summary.json',json.dumps(summary).encode())
    print(dict(summary),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('through',type=int,choices=(29,31,33))
    p.add_argument('out',type=Path);p.add_argument('dirs',type=Path,nargs='+')
    p.add_argument('--jobs',type=int,default=6);p.add_argument('--carry',type=Path)
    p.add_argument('--segmented',action='store_true',help='keep previous files immutable and reference them from a flat manifest')
    p.add_argument('--new-only',action='store_true',help='omit existing exact boards with equal or smaller proof bodies')
    a=p.parse_args();pack(a.dirs,a.through,a.out,a.jobs,a.carry,a.segmented,a.new_only)
