"""Run independent H9/33 parent replays while the last K8 certificate is being built.
A partial run has no authority to declare completion. No scores or search hints.
SPDX-License-Identifier: GPL-3.0-only
"""
import os,json,time,hashlib,gzip,argparse
from pathlib import Path as P
from concurrent.futures import ThreadPoolExecutor
from h9_whole import D,BASE,plan,parsed,encode,Replay,need,header,load,save,rows,cid,combine,checkparents
EXE=P('build/replay')
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while block:=f.read(1<<20):h.update(block)
    return h.hexdigest()
def files():
    _,old,active=plan()
    parts={}
    for f in sorted(D.glob('h9_checked_sealed*/trials.jsonl')):
        for r in rows(f):
            q=parsed(r['head'])
            if q in active and r.get('through')==33 and r.get('result')=='SAFE'and r.get('verified_nodes',0)>0:
                parts[q]=(r,f.parent/'proofs'/(r['sha256']+'.bin.gz'))
    for q in old:
        if cid(q).is_file():
            r=load(cid(q));parts[q]=(r,P(r['certificate']))
    expected=set(old+active)
    need(set(parts)<=expected,'unexpected history')
    return expected,parts
def state(path):
    s=path.stat()
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def run(dest,jobs,complete,preview):
    exe=sha(EXE);goals,parts=files()
    missing=sorted(goals-set(parts))
    need(1<=jobs<=12,'unreasonable parallelism')
    if complete:need(not missing and len(parts)==118,'unresolved parents')
    else:need(len(parts)>=117,'not ready')
    print('Available',len(parts),'missing',list(map(encode,missing)),flush=True)
    if preview:
        print('nodes',sum(v[0]['verified_nodes']for v in parts.values()),
            'largest',sorted([(v[0]['verified_nodes'],encode(k))for k,v in parts.items()],reverse=True)[:5])
        return
    if not complete:dest.mkdir()
    def item(q):
        r,path=parts[q]
        need(r['result']=='SAFE' and r['head']==encode(q) and r['through']==33 and r['verified_nodes']>0,'wrong record')
        stats=state(path)
        filehash=sha(path)
        common=dict(history=encode(q),end=33,sha256=r['sha256'],verified_nodes=r['verified_nodes'],file=str(path))
        key=dict(proof=common,compressed=filehash,checker=exe,size=r['body_bytes'])
        checked=dest/(bytes(q).hex()+'.json')
        if complete and checked.is_file() and load(checked)==key and state(path)==stats:
            return common
        start=time.monotonic()
        with gzip.open(path,'rb')as z,Replay()as judge:
            first=z.readline(260)
            need(first.endswith(b'\n')and header(first)[:3]==(b'H35c',33,q),'wrong prefix')
            h=hashlib.sha256()
            def feed():
                h.update(first);yield first
                while chunk:=z.read(1<<20):h.update(chunk);yield chunk
            result=judge.frames(len(first)+r['body_bytes'],feed(),first.rstrip())
            need(result[0]==r['verified_nodes']>0 and h.hexdigest()==r['sha256'],'unverified parent')
        need(state(path)==stats and sha(EXE)==exe,'input changed during replay')
        save(checked,key)
        print('REPLAYED',encode(q),r['verified_nodes'],round(time.monotonic()-start,2),flush=True)
        return common
    order=sorted(parts,key=lambda q:-parts[q][0]['verified_nodes'])
    with ThreadPoolExecutor(jobs)as pool:records=list(pool.map(item,order))
    need(sha(EXE)==exe,'checker changed')
    records.sort(key=lambda r:parsed(r['history']))
    print('verified',len(records),'nodes',sum(r['verified_nodes']for r in records),flush=True)
    if not complete:return
    checkparents([parsed(r['history'])for r in records])
    answers=combine(records,'H9',33)
    need(len(records)==118 and len(answers)==223,'incomplete cover')
    final=dict(through=33,after='H8 H9',parts=records,answers=answers,verified_nodes=sum(x['verified_nodes']for x in records))
    save(dest/'H9-B33-combined.json',final)
    print('Exact full partition',len(records),len(answers),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('dest',type=P);p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--complete',action='store_true');p.add_argument('--preview',action='store_true')
    a=p.parse_args();run(a.dest,a.jobs,a.complete,a.preview)
