"""Compact partial archives for mixed depths. Never emits a game-level PASS.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,sys,json,gzip,time,subprocess,os,tempfile,hashlib,threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from contextlib import ExitStack
from pathlib import Path
from archive import member_header,member,stream
from defense import Replay,need,header,parsed,encode,digest,atomic
from check import cell
from cover import symmetry
from queue33 import rows
MAGIC=b'H35-PARTIAL-1 '
def pack(d,dest,names):
    chosen={}
    for name in names:
        for r in rows(d/name/'roots.jsonl'):
            if r['result']!='SAFE':continue
            q=parsed(r['head'])
            need(len(q)==4 and q[:2]==parsed('H8 H9')and r['through']in(27,29,31,33),'wrong root')
            key=(r['through'],q[2])
            if key not in chosen or chosen[key]['body_bytes']>r['body_bytes']:chosen[key]=r
    need(0<len(chosen)<=472 and not dest.exists(),'empty input or destination exists')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False)as f:
        tmp=Path(f.name)
        try:
            with subprocess.Popen(['zstd','-q','-T4','-8','-c'],stdin=subprocess.PIPE,stdout=f) as z:
                z.stdin.write(MAGIC+str(len(chosen)).encode()+b'\n')
                for r in sorted(chosen.values(),key=lambda r:(r['through'],r['head'].split()[-1],r['head'])):
                    data=gzip.decompress(Path(r['certificate']).read_bytes())
                    v,t,q,_=header(data)
                    need(digest(data)==r['sha256']and t==r['through']and encode(q)==r['head'],'modified input')
                    z.stdin.write(('%d %s\n'%(len(data),r['sha256'])).encode())
                    z.stdin.write(data)
                z.stdin.close();need(z.wait()==0,'compression failed')
            f.flush();os.fsync(f.fileno())
            tmp.replace(dest)
        finally:tmp.unlink(missing_ok=True)
    print('saved',len(chosen),dest.stat().st_size,flush=True)
def coverage(records):
    orbits,ref=symmetry('H9')
    by=defaultdict(set)
    for row in records:
        q=parsed(row['history']);t=row['end']
        need(t in (27,29,31,33)and len(q)==4 and q[:2]==parsed('H8 H9'),'wrong scope')
        k=min(q[2],ref(q[2]))
        need(k in orbits and k not in by[t],'bad or duplicate orbit')
        by[t].add(k)
    res={}
    for t in sorted(by):
        keys=set.union(*(s for e,s in by.items()if e>=t))
        res[t]=dict(at_depth=len(by[t]),at_least=len(keys),thirds=sum(len(orbits[b])for b in keys),
            missing=[cell(max(orbits[i]))for i in sorted(set(orbits)-keys)])
    return res
def verify(src,checker,jobs,report=None):
    need(1<=jobs<=128,'bad parallelism')
    start=time.monotonic();done=[];pending=set();lock=threading.Lock();tls=threading.local()
    with ExitStack()as sessions,subprocess.Popen(['zstd','-dcq','--',str(src)],stdout=subprocess.PIPE)as z:
        line=z.stdout.readline(64);need(line.startswith(MAGIC) and line.endswith(b'\n'),'bad partial archive')
        n=int(line[len(MAGIC):]);need(0<n<=472,'invalid count')
        def check(f,desc):
            with f:
                if not hasattr(tls,'replay'):
                    with lock:tls.replay=sessions.enter_context(Replay(checker))
                return member(f,tls.replay,desc)
        with ThreadPoolExecutor(max_workers=jobs)as pool:
            for _ in range(n):
                if len(pending)>=jobs+2:
                    batch,pending=wait(pending,return_when=FIRST_COMPLETED)
                    done.extend(f.result()for f in batch)
                desc=member_header(z.stdout)
                f=tempfile.SpooledTemporaryFile(max_size=2*1024**2)
                try:
                    for b in stream(z.stdout,desc[0]-len(desc[2])):f.write(b)
                    f.seek(0)
                    pending.add(pool.submit(check,f,desc))
                except BaseException:
                    f.close();raise
            done.extend(f.result()for f in pending)
        need(not z.stdout.read(1)and z.wait()==0,'trailing data or read error')
    out=dict(result='VERIFIED_PARTS_ONLY',parts=len(done),coverage=coverage(done),nodes=sum(x['nodes']for x in done),
             raw=sum(x['raw']for x in done),archive_bytes=src.stat().st_size,seconds=round(time.monotonic()-start,3))
    print(json.dumps(out),flush=True)
    if report:
        out['members']=sorted(done,key=lambda r:(r['end'],r['history']))
        atomic(report,(json.dumps(out,indent=1)+'\n').encode())
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path);p.add_argument('--pack',type=Path)
    p.add_argument('--from-dirs',nargs='+',default=['t27','j27','swapjoined','j33'])
    p.add_argument('--jobs',type=int,default=3);p.add_argument('--checker',default='build/replay')
    p.add_argument('--report',type=Path);a=p.parse_args()
    if a.pack:pack(a.pack,a.archive,a.from_dirs)
    verify(a.archive,a.checker,a.jobs,a.report)
