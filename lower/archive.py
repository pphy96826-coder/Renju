"""Compact streaming H35 archive. Requires the zstd command and build/replay.
Every member has an exact length and SHA-256. Validation derives all Black
thirds from the independently replayed prefixes, without trusting an index.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import os, sys, re, json, gzip, time, argparse, hashlib, subprocess, tempfile
from defense import Replay, need, header, encode
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from threading import Lock,local
from cover import combine
MAGIC=b'H35-ARCHIVE-1\n'
def stream(f,n):
    while n:
        d=f.read(min(n,262144))
        need(d,'truncated frame');yield d
        n-=len(d)
def pack(folder,report,dest,level):
    need(not dest.exists(),'output already exists')
    manifest=json.loads(report.read_text())
    rows=manifest['parts']
    need(len(rows)==118,'incomplete report')
    # Group similar positions together. Each member can be replayed alone.
    rows.sort(key=lambda r:(r['history'].split()[-1],r['history']))
    dest.parent.mkdir(parents=True,exist_ok=True)
    t=time.monotonic()
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False)as tmp:
        path=Path(tmp.name)
        try:
            with subprocess.Popen(['zstd','-q','-T2','-'+str(level),'-c'],stdin=subprocess.PIPE,stdout=tmp)as z:
                z.stdin.write(MAGIC)
                for row in rows:
                    f=row['file'];need(Path(f).name==f and f.endswith('.bin.gz'),'invalid member name')
                    n=row['raw'];sha=row['sha256'];h=hashlib.sha256()
                    z.stdin.write(('%d %s\n'%(n,sha)).encode())
                    with gzip.open(folder/f,'rb')as inp:
                        for block in stream(inp,n):
                            h.update(block);z.stdin.write(block)
                        need(not inp.read(1) and h.hexdigest()==sha,'source/report mismatch')
                z.stdin.close()
                need(z.wait()==0,'zstd failed')
            tmp.flush();os.fsync(tmp.fileno())
            print(json.dumps(dict(level=level,compressed=path.stat().st_size,original=sum(r['raw']for r in rows),
                gzip=sum(r['bytes']for r in rows),seconds=round(time.monotonic()-t,4))),flush=True)
            path.replace(dest)
        finally:path.unlink(missing_ok=True)
def member_header(f):
    desc=f.readline(108)
    need(re.fullmatch(rb'[1-9][0-9]{0,17} [0-9a-f]{64}\n',desc),'invalid member description')
    size,expected=desc.split();size=int(size)
    pre=f.readline(512)
    need(pre.endswith(b'\n')and len(pre)<=size,'invalid member header')
    tag,end,q,_=header(pre)
    need(tag in (b'H35a',b'H35b',b'H35c')and len(q)==4,'not a Black-third partition')
    return size,expected,pre,end,q
def member(f,verify,descriptor):
    size,expected,pre,end,q=descriptor
    h=hashlib.sha256()
    def payload():
        h.update(pre);yield pre
        for b in stream(f,size-len(pre)):h.update(b);yield b
    cnt=verify.frames(size,payload(),pre[:-1])
    need(h.hexdigest()==expected.decode(),'member digest failed')
    return dict(history=encode(q),end=end,nodes=cnt[0],raw=size,sha256=h.hexdigest())
def replay(src,exe,white,end,jobs=1):
    need(1<=jobs<=118,'invalid parallelism')
    t=time.monotonic();rows=[]
    with ExitStack()as context,subprocess.Popen(['zstd','-q','-dc','--',str(src)],stdout=subprocess.PIPE)as z:
        need(z.stdout.readline(32)==MAGIC,'wrong archive')
        if jobs==1:
            with Replay(exe)as native:
                for i in range(118):rows.append(member(z.stdout,native,member_header(z.stdout)))
        else:
            # Decompress sequentially, queue bounded temporary members.
            # Each worker replays an entire independent Black-third proof.
            lock=Lock();tls=local()
            def verify(f,desc):
                with f:
                    if not hasattr(tls,'check'):
                        with lock:tls.check=context.enter_context(Replay(exe))
                    return member(f,tls.check,desc)
            with ThreadPoolExecutor(max_workers=jobs)as workers:
                queued=set()
                for i in range(118):
                    if len(queued)>=jobs*2:
                        done,queued=wait(queued,return_when=FIRST_COMPLETED)
                        rows.extend(v.result()for v in done)
                    desc=member_header(z.stdout)
                    tmp=tempfile.SpooledTemporaryFile(max_size=2*1024**2)
                    try:
                        for b in stream(z.stdout,desc[0]-len(desc[2])):tmp.write(b)
                        tmp.seek(0)
                        queued.add(workers.submit(verify,tmp,desc))
                    except BaseException:tmp.close();raise
                rows.extend(v.result()for v in queued)
        need(not z.stdout.read(1)and z.wait()==0,'trailing data or decompression failure')
    answers=combine(rows,white,end)
    print(json.dumps(dict(result='PASS',through=end,white=white,black_thirds=len(answers),parts=len(rows),
            nodes=sum(r['nodes']for r in rows),raw=sum(r['raw']for r in rows),
            archive=src.stat().st_size,jobs=jobs,seconds=round(time.monotonic()-t,4))),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('through',type=int)
    p.add_argument('--white',choices=['H9','G9'],default='H9')
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--checker',default='build/replay')
    p.add_argument('--pack',type=Path)
    p.add_argument('--report',type=Path)
    p.add_argument('--level',type=int,choices=range(1,20),default=8)
    a=p.parse_args()
    if a.pack:
        need(a.report and not a.archive.exists(),'provide the verified report and a fresh output')
        try:
            pack(a.pack,a.report,a.archive,a.level)
            replay(a.archive,a.checker,a.white,a.through,a.jobs)
        except BaseException:
            a.archive.unlink(missing_ok=True);raise
    else:replay(a.archive,a.checker,a.white,a.through,a.jobs)
if __name__=='__main__':main()
