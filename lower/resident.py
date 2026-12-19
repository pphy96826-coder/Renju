"""Persistent constructors and independent replay workers, one fixed horizon.
Search order uses previous costs. Incomplete jobs get optional bounded retries
at the SAME horizon. A byte stream is never accepted merely on a cache hit.
SPDX-License-Identifier: GPL-3.0-only
"""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import ExitStack
from pathlib import Path
from collections import Counter
from threading import local, Lock
import argparse, json, time, os, hashlib, sys
from defense import Worker, Replay, parsed, accept, need, atomic, encode, digest
from bank import Bank
from ordering import load_plan,replace

def batch(tasks,args,flags,outdir):
    # Backpressure bounds the number of completed witnesses not yet replayed.
    # A worker that finishes early takes the next largest outstanding branch.
    with ExitStack() as resources:
        initialize=Lock();thread=local()
        def search(job):
            if not hasattr(thread,'solver'):
                with initialize:
                    thread.solver=resources.enter_context(Worker(args.through,args.cap,args.width,args.exe,flags))
            idx,q=job
            rec,data=thread.solver.search(q)
            rec['id']=idx
            return rec,data,q
        def validate(candidate):
            rec,data,q=candidate
            if not hasattr(thread,'verify'):
                with initialize:
                    thread.verify=resources.enter_context(Replay(args.checker,args.cross))
            return accept(rec,data,thread.verify,q,None if args.discard else outdir)
        with ThreadPoolExecutor(max_workers=args.jobs)as gen,ThreadPoolExecutor(max_workers=args.verify)as ver:
            active=set();checking=set();todo=iter(tasks);finished=False
            while not finished or active or checking:
                while not finished and len(active)<args.jobs and len(checking)<2*args.verify:
                    job=next(todo,None)
                    if job is None:finished=True;break
                    active.add(gen.submit(search,job))
                if not active and not checking:break
                ready,_=wait(active|checking,return_when=FIRST_COMPLETED)
                for f in ready:
                    if f in checking:
                        checking.remove(f)
                        yield f.result()
                    else:
                        active.remove(f)
                        rec,d,q=f.result()
                        if d is None:yield rec
                        else:checking.add(ver.submit(validate,(rec,d,q)))

def costs(path):
    previous={}
    if path:
        for line in Path(path).read_text().splitlines():
            r=json.loads(line)
            previous[r['head']]=float(r.get('visits',r.get('nodes',0)))+int(r.get('result')in ('UNKNOWN','LIMIT'))*1e12
    return previous

def run(args):
    q=[parsed(x)for x in args.input.read_text().splitlines() if x.strip()]
    need(3<=args.through<=35 and args.through%2==1 and all(0<len(p)<args.through for p in q),'invalid horizon')
    need(args.jobs>=1 and args.verify>=1 and args.cap>0 and 1<=args.width<=225 and 0<=args.retry<=2,'invalid budget')
    need(q and len(set(q))==len(q),'empty task or duplicate prefix')
    schedule=costs(args.prev)
    alternatives=load_plan(args.alternates)
    tried={i:{q0[-1]}for i,q0 in enumerate(q,1)}
    work=list(enumerate(q,1));work.sort(key=lambda j:-schedule.get(encode(j[1]),0))
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    log=out/'trials.jsonl'
    need(not log.exists(),'please use a fresh report path')
    settings=dict(TAIL=args.tail,CACHE=4,CBITS=args.bits,FOLD=args.fold,PERSIST=1,
                  NEAR=args.near,SLICE=args.slice,SLICE_K=args.slice_k,TRACE=0)
    if args.bank:settings['BANK']=str(args.bank)
    if args.advice:settings['ADVICE']=str(args.advice)
    if args.slice or args.retry:settings['DEFER_LOG']=1
    metadata=dict(through=args.through,jobs=args.jobs,checkers=args.verify,cap=args.cap,width=args.width,
        exe=digest(Path(args.exe).read_bytes()),replay=digest(Path(args.checker).read_bytes()),
        input_sha=digest(args.input.read_bytes()),positions=len(work))
    atomic(out/'settings.json',(json.dumps(metadata,indent=1)+'\n').encode())
    begin=time.monotonic();results={};trials=[]
    with log.open('x')as stream:
        for stage in range(1+args.retry):
            if not work:break
            flags=dict(settings)
            if stage:
                # Probe local suggestions and limit the first few unforced
                # choices; move limits for Black are never introduced.
                flags.update(SLICE=args.slice or max(1000,args.cap//(100*stage)),
                             NEAR=args.near or 6,POLICY=9 if stage==1 else 1)
                if stage>1:
                    # Only after two misses, and only when the caller has
                    # explicitly enabled substitution at the fourth ply.
                    work=[(i,replace(q[i-1],alternatives,tried[i]))for i,prefix in work]
                    for i,prefix in work:tried[i].add(prefix[-1])
                    with Bank(out/'delays.sqlite')as bank:
                        for r in trials:
                            for record in r['delays']:bank.delay(record)
                        bank.save(out/'history.bank')
                    flags.update(ADVICE=str(out/'history.advice'))
            for r in batch(work,args,flags,out/'proofs'):
                r['origin']=encode(q[r['id']-1])
                r['changed_fourth']=r['origin']!=r['head']
                r.update(round=stage,elapsed=round(time.monotonic()-begin,6),flags=flags)
                results[r['id']]=r;trials.append(r)
                stream.write(json.dumps(r,sort_keys=True)+'\n');stream.flush()
                if not args.quiet:print(r['id'],r['head'],r['result'],r['visits'],r['elapsed'],flush=True)
            work=[x for x in work if results[x[0]]['result']not in ('SAFE','WHITE_WIN')]
            work.sort(key=lambda j:-results[j[0]]['visits'])
    need(len(results)==len(q),'missing task')
    summary=dict(metadata,wall=round(time.monotonic()-begin,6),counts=Counter(r['result']for r in results.values()),
        trials=len(trials),retained=not args.discard,unresolved=[encode(j[1])for j in work])
    for key in ('visits','cpu','replay_seconds','verified_nodes','body_bytes','hits','negative','reuse_bytes',
                'symmetry','bank','near','hints','used','deferred','alternate','demoted','pair','fork','quiet','one'):
        summary[key]=round(sum(r.get(key,0)for r in trials),6)
    atomic(out/'summary.json',(json.dumps(summary,indent=2)+'\n').encode())
    print(json.dumps(summary),flush=True)
    return 1 if work else 0
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('through',type=int)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--verify',type=int,default=2)
    p.add_argument('--width',type=int,default=10)
    p.add_argument('--bits',type=int,default=15)
    p.add_argument('--tail',type=int,default=63)
    p.add_argument('--fold',type=int,default=5)
    p.add_argument('--near',type=int,default=0)
    p.add_argument('--slice',type=int,default=0)
    p.add_argument('--slice-k',type=int,default=7)
    p.add_argument('--retry',type=int,default=0)
    p.add_argument('--cap',type=int,default=8000000)
    p.add_argument('--prev',type=Path)
    p.add_argument('--alternates',type=Path,help='with --retry 2, try another White fourth after two misses')
    p.add_argument('--bank',type=Path)
    p.add_argument('--advice',type=Path)
    p.add_argument('--exe',default='build/hold')
    p.add_argument('--checker',default='build/replay')
    p.add_argument('--cross',action='store_true')
    p.add_argument('--discard',action='store_true',help='benchmark only, after full replay')
    p.add_argument('--quiet',action='store_true')
    sys.exit(run(p.parse_args()))
