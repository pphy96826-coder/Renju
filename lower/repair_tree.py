"""Fill exact missing branches of a partial Black decision and recheck the joined witness.
Can be applied recursively to B7, B9, B11 etc. Never promote a partial result.
SPDX-License-Identifier: GPL-3.0-only
"""
import late_config
import argparse,json,time,gzip,threading,sys,tempfile
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from contextlib import ExitStack
from collections import Counter
from check import cell
from defense import Worker,Replay,accept,need,parsed,encode,atomic,digest,header
from queue33 import rows
from share_moves import Decisions,key,exact_history
from join33 import read_partial
from split import Assembly
def partials(source,end):
    for r in rows(source/'roots.jsonl'):
        if r['through']==end and 'partial'in r:
            q=parsed(r['head']);need(len(q)%2==0 and len(q)>=6,'expected even decision below B5')
            parts=tuple(q+(v['black'],)for v in r['failures'])
            yield q,source/'partial'/r['partial'],parts
def emit(r,f):
    print(json.dumps(r,separators=(',',':')),file=f,flush=True)
def check_file(r,q,end):
    data=gzip.decompress(Path(r['certificate']).read_bytes())
    v,t,h,_=header(data)
    need(v==b'H35c'and t==end and h[:-1]==q and digest(data)==r['sha256'] and r['reply']==cell(h[-1])and r['verified_nodes']>0,'unbound repair')
    return data
def search(a,missing,known):
    dest=a.out/'pieces'
    need(not(dest/'trials.jsonl').exists(),'use a new repair run')
    dest.mkdir(exist_ok=True,parents=True)
    cfg=dict(FRESH=1,EDGE_DEPTH=6,SPILL_EDGES=1,CBITS=a.bits,POLICY=a.policy,SLICE_K=5,
             WHITE_ROOT=a.top,WHITE_NEXT=a.next,SLICE=a.slice,SCOUT_N=a.scout,SCOUT_DIV=5,PIVOT_LOG=1)
    if getattr(a,'losses',None):cfg['LOSSES']=str(a.losses.resolve())
    cfg.update(late_config.settings(a))
    if a.advice:cfg['ADVICE']=str(a.advice.resolve())
    if getattr(a,'bank',None):cfg['BANK']=str(a.bank.resolve())
    spec=dict(end=a.end,cap=a.cap,width=a.width,settings=cfg,solver=digest(Path(a.exe).read_bytes()),size=len(missing))
    atomic(dest/'settings.json',(json.dumps(spec)+'\n').encode())
    library={key(h,a.end):v for h,v in known.items() if a.shared and a.end-len(h)>=8}
    shared=Decisions(a.end,a.shared<<20)
    local=threading.local();lock=threading.Lock()
    with ExitStack()as resources,(dest/'trials.jsonl').open('x')as report:
        def task(q):
            if not hasattr(local,'solver'):
                with lock:
                    local.solver=resources.enter_context(Worker(a.end,a.cap,a.width,a.exe,cfg))
                    local.check=resources.enter_context(Replay())
            token=digest(bytes([a.end])+bytes(q))+'.gz'
            cached=next((p/'pieces/ledger'/token for p in a.prev if (p/'pieces/ledger'/token).exists()),None)
            def attempt():
                existing=library.get(key(q,a.end)) if library and a.end-len(q)>=8 else None
                if existing:return exact_history(q,existing,a.end)
                return local.solver.search(q,seed=gzip.decompress(cached.read_bytes())if cached else None)
            rec,data=shared.get(q,attempt)
            if data is not None:
                accept(rec,data,local.check,q,dest/'proofs')
                need(rec['result']=='SAFE','unexpected terminal')
            else:
                atomic(dest/'ledger'/token,gzip.compress(local.solver.journal(),compresslevel=1,mtime=0))
            return q,rec
        with ThreadPoolExecutor(max_workers=a.jobs)as pool:
            for f in as_completed([pool.submit(task,q)for q in missing]):
                q,r=f.result();emit(r,report)
                if r['result']=='SAFE':known[q]=r
                print(r['head'],r['result'],r['visits'],flush=True)
def run(a):
    work=list(partials(a.source,a.end));known={};complete={}
    direct=[r for r in rows(a.source/'roots.jsonl')if r['result']=='SAFE'and r['through']==a.end]
    need(work or direct,'no split parents')
    if a.best:
        picked={}
        for q,f,ks in sorted(work,key=lambda x:(len(x[2]),x[0])):
            if len(picked.setdefault(q[:-1],[]))<a.best:picked[q[:-1]].append((q,f,ks))
        work=[row for v in picked.values()for row in v]
    if getattr(a,'max_gaps',0):
        skipped=[(encode(q),len(parts))for q,path,parts in work if len(parts)>a.max_gaps]
        work=[row for row in work if len(row[2])<=a.max_gaps]
        atomic(a.out/'deferred.json',(json.dumps(skipped)+'\n').encode())
        print('deferred choices',len(skipped),flush=True)
    for prev in a.prev+[a.out]:
        for p in (prev/'pieces/trials.jsonl',prev/'trials.jsonl'):
            for r in rows(p):
                if r['result']!='SAFE'or r['through']!=a.end:continue
                q=parsed(r['head']);need(len(q)%2==1 and r.get('verified_nodes',0)>0,'bad previous row')
                known[q]=r
                if p.parent==a.out:complete[q]=r
    a.out.mkdir(parents=True,exist_ok=True)
    if direct:
        with Replay()as judge,(a.out/'trials.jsonl').open('a')as f:
            for r in direct:
                q=parsed(r['head'])
                if q[:-1]in known:continue
                need(len(q)>=6 and not len(q)%2,'wrong decision length')
                r.update(head=encode(q[:-1]),reply=cell(q[-1]))
                data=check_file(r,q[:-1],a.end);judge.check(data,q[:-1],a.end)
                emit(r,f);known[q[:-1]]=r;complete[q[:-1]]=r
    missing=sorted({h for q,_,ks in work for h in ks if h not in known and q[:-1]not in known})
    need(a.end%2 and 3<=a.end<=33 and a.jobs>0 and a.cap>0,'invalid settings')
    a.out.mkdir(parents=True,exist_ok=True)
    if not a.join_only and missing:search(a,missing,known)
    pending=set()
    with Replay()as judge,(a.out/'trials.jsonl').open('a')as f:
        for q,file,keys in work:
            if q[:-1]in known or q[:-1]in complete:continue
            left=set(keys)-known.keys()
            if left:pending.update(left);continue
            job=Assembly(q,a.end,1<<20)
            job.spool=tempfile.SpooledTemporaryFile(max_size=job.threshold)
            try:
                ids=read_partial(file,job)
                need(set(ids)=={k[-1]for k in keys}and len(ids)==len(keys),'wrong branch set')
                for h in keys:job.append(h[-1],check_file(known[h],h,a.end))
                r=job.finalize(judge,a.out/'proofs')
                need(r['result']=='SAFE'and r['head']==encode(q),'joined replay mismatch')
                r.update(head=encode(q[:-1]),reply=cell(q[-1]),restored=len(keys))
                check_file(r,q[:-1],a.end)
                emit(r,f);complete[q[:-1]]=r;print('PASS',encode(q),r['verified_nodes'],flush=True)
            finally:job.close()
    leftover=sorted(z for z in pending if z[:-2]not in complete)
    atomic(a.out/'gaps.txt',''.join(encode(q)+'\n'for q in leftover).encode())
    print('repaired',len(complete),'outstanding',len(leftover),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('end',type=int);p.add_argument('out',type=Path)
    p.add_argument('--prev',type=Path,nargs='+',default=[]);p.add_argument('--advice',type=Path)
    p.add_argument('--losses',type=Path)
    p.add_argument('--max-gaps',type=int,default=0,help='defer choices with more unresolved children, leaving them explicitly open')
    p.add_argument('--shared',type=int,default=128,help='MiB for identical real White decisions within this repair')
    p.add_argument('--join-only',action='store_true');p.add_argument('--exe',default='build/branch')
    for name,value in dict(best=0,jobs=10,bits=17,cap=26000000,width=8,top=13,next=10,scout=8,slice=1050000,policy=13).items():
        p.add_argument('--'+name,type=int,default=value)
    run(late_config.flags(p).parse_args())
