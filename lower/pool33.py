"""Portable cache of individual verified B5 witnesses. Includes no negative evidence.
The archive is not a proof of complete coverage. Restore replays every witness.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,json,sys,subprocess,os,time,tempfile,gzip,threading
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from contextlib import ExitStack
from pathlib import Path
from collections import Counter
from queue33 import proofrows
from agenda33 import signature
from defense import Replay,accept,header,digest,encode,parsed,need,atomic
from check import cell
MAGIC=b'H35-B5-POOL-1 '
def pack(d,dest):
    paths=sorted(p.parent for p in d.rglob('trials.jsonl'))
    db={}
    need(not dest.exists(),'destination already present')
    for t in [27,29,31,33]:
        for q,r in proofrows(d,t,paths):
            k=signature(q,t)
            if k not in db or r['body_bytes']<db[k]['body_bytes']:db[k]=r
    need(db,'no witnesses')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False)as tmp:
        path=Path(tmp.name)
        try:
            with subprocess.Popen(['zstd','-q','-T5','-8','-c'],stdin=subprocess.PIPE,stdout=tmp)as z:
                z.stdin.write(MAGIC+str(len(db)).encode()+b'\n')
                for key,r in sorted(db.items(),key=lambda kv:(kv[1]['through'],kv[1]['reply'],kv[1]['head'])):
                    data=gzip.decompress(Path(r['certificate']).read_bytes())
                    tag,end,q,body=header(data)
                    need(r['sha256']==digest(data)and tag==b'H35c'and end==r['through']and
                         len(q)==6 and q[:-1]==parsed(r['head'])and key==signature(q[:-1],end)and
                         len(body)>0 and r.get('verified_nodes',0)>0,'witness mismatch')
                    z.stdin.write(('%d %s\n'%(len(data),r['sha256'])).encode());z.stdin.write(data)
                z.stdin.close();need(z.wait()==0,'compression failure')
            tmp.flush();os.fsync(tmp.fileno());path.replace(dest)
        finally:path.unlink(missing_ok=True)
    print('stored',len(db),dest.stat().st_size,flush=True)
def read(src,dest=None,exe='build/replay',jobs=4,report=None):
    start=time.monotonic()
    need(0<jobs<=128,'bad parallelism')
    tls=threading.local();lock=threading.Lock();pending=set();seen=set()
    counts=Counter();total=Counter()
    if dest:dest.mkdir(exist_ok=False,parents=True)
    with ExitStack()as sessions,subprocess.Popen(['zstd','-qdc','--',str(src)],stdout=subprocess.PIPE)as z:
        f=z.stdout;line=f.readline(64);need(line.startswith(MAGIC)and line.endswith(b'\n'),'bad B5 pool')
        n=int(line[len(MAGIC):]);need(0<n<10**7,'invalid number of witnesses')
        out=sessions.enter_context((dest/'trials.jsonl').open('x'))if dest else None
        def check(sha,data):
            if not hasattr(tls,'v'):
                with lock:tls.v=sessions.enter_context(Replay(exe))
            need(digest(data)==sha,'corrupt child')
            tag,t,q,body=header(data)
            need(tag==b'H35c'and len(q)==6 and q[:2]==parsed('H8 H9'),'unexpected prefix')
            r=dict(head=encode(q[:-1]),reply=cell(q[-1]),through=t,sha256=sha,body_bytes=len(body))
            return signature(q[:-1],t),accept(r,data,tls.v,q[:-1],dest/'proofs'if dest else None)
        def collect(items):
            for fut in items:
                k,r=fut.result()
                need(k not in seen and r['result']=='SAFE','duplicate or bad witness')
                seen.add(k);counts[r['through']]+=1
                for key in ('verified_nodes','body_bytes','explicit','grouped'):total[key]+=r[key]
                if out:print(json.dumps(r),file=out)
                if len(seen)%5000==0:print('rechecked',len(seen),round(time.monotonic()-start,2),flush=True)
        with ThreadPoolExecutor(max_workers=jobs)as pool:
            for _ in range(n):
                if len(pending)>=2*jobs:
                    batch,pending=wait(pending,return_when=FIRST_COMPLETED);collect(batch)
                size,sha=f.readline(100).split();size=int(size)
                need(0<size<=512*1024**2 and len(sha)==64,'invalid size or SHA-256')
                data=f.read(size);need(len(data)==size,'short witness')
                pending.add(pool.submit(check,sha.decode('ascii'),data))
            collect(pending)
        need(len(seen)==n and not f.read(1)and z.wait()==0,'truncated or trailing data')
    obj=dict(status='REPLAYED_CHILDREN_ONLY',counts=counts,totals=total,seconds=round(time.monotonic()-start,3),
             bytes=src.stat().st_size)
    if report:atomic(report,(json.dumps(obj,indent=1)+'\n').encode())
    print(json.dumps(obj),flush=True);return obj
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--pack',type=Path);p.add_argument('--restore',type=Path)
    p.add_argument('--checker',default='build/replay');p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--report',type=Path)
    a=p.parse_args()
    if a.pack:pack(a.pack,a.archive)
    read(a.archive,a.restore,a.checker,a.jobs,a.report)
