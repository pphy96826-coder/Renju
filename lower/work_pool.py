"""Adaptive worker pool for a finite list of real White obligations.
Adjust issue rate only at task boundaries. Running solvers keep their stack.
All proofs are replayed before publication. SPDX-License-Identifier: GPL-3.0-only
"""
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from contextlib import ExitStack
from collections import Counter
from pathlib import Path
from math import ceil
import os,time,json,threading,argparse,gzip,shutil
from defense import Worker,Replay,accept,need,parsed,encode,atomic,digest
from attack_keys import address
from harvest import legal
from queue33 import rows
from throughput import system
import pool_stream

def adjust(current,running,busy,capacity,maximum,runqueue=0):
    """Running counts dispatched jobs, including initialization and replay."""
    goal=max(1,capacity-2)
    space=goal-busy
    if runqueue>capacity+2:
        space=min(space,capacity-runqueue)
    if space>1:
        return min(maximum,max(1,running+min(12,ceil(space))))
    if space<-.75:
        return max(1,min(current,running)-min(16,ceil(-space)))
    return max(1,min(maximum,current))

def tasks(plan,t,ignore,exclude=()):
    """Smaller outstanding subsets first. Resolve a D4 orbit only once."""
    result=[];seen=set(ignore)
    for r in sorted(plan,key=lambda x:(len(x['leaves']),x.get('price',0)or 0,x['head'])):
        for h in r['leaves']:
            q=parsed(h)
            need(5<=len(q)<t and len(q)%2 and legal(q),'invalid real task')
            if pool_stream.excluded(q,exclude):continue
            k=address(q)
            if k not in seen:result.append(q);seen.add(k)
    return result

class Supplements:
    """Accept only complete, immutable plan files from the search planner.
    A final SEALED marker means every input file for this pool is visible.
    """
    def __init__(self,path,t,known,exclude=()):
        self.exclude=exclude
        self.path=path;self.t=t;self.known=set(known);self.loaded=set()
        if path is not None:path.mkdir(exist_ok=True,parents=True)
    def pull(self):
        if self.path is None:return [],True
        sealed=(self.path/'SEALED').is_file()
        add=[]
        for p in sorted(self.path.glob('plan-*.json')):
            if p.name in self.loaded:continue
            q=tasks(json.loads(p.read_bytes()),self.t,self.known,self.exclude)
            self.loaded.add(p.name);self.known.update(map(address,q));add.extend(q)
        return add,sealed

class Engines:
    """One pair per active thread. Close independent pairs concurrently."""
    def __init__(self):
        self.stacks=[];self.lock=threading.Lock();self.local=threading.local()
    def __enter__(self):return self
    def get(self,t,a,cfg):
        l=self.local
        if not hasattr(l,'worker'):
            with ExitStack()as pair:
                if getattr(a,'paired',False):cfg=pool_stream.configure(pair,cfg)
                l.worker=pair.enter_context(Worker(t,a.chunk,a.width,a.exe,cfg))
                l.judge=pair.enter_context(Replay())
                with self.lock:self.stacks.append(pair.pop_all())
        return l
    def __exit__(self,*exc):
        if not self.stacks:return
        with ThreadPoolExecutor(max_workers=min(16,len(self.stacks)))as pool:
            jobs=[pool.submit(pair.__exit__,*exc) for pair in self.stacks]
            for job in jobs:job.result()

def records(d):
    yield from rows(d/'trials.jsonl')
    yield from rows(d/'pieces/trials.jsonl')

def ledger_options(previous,mode='auto',scale=1):
    """On resume a full ledger needs eviction or it can never learn another edge."""
    need(mode in ('auto','refresh','fixed') and 1<=scale<=8,'bad ledger options')
    enabled=mode=='refresh' or (mode=='auto' and (bool(previous) or scale>1))
    need(scale==1 or enabled,'cannot enlarge a fixed ledger')
    return dict(TRIM_EDGES=1,EDGE_FACTOR=scale,EDGE_KEEP=scale) if enabled else {}

def run(a):
    t=a.end
    paired=getattr(a,'paired',False)
    fixed=getattr(a,'fixed_slots',False)
    if paired and str(a.exe)=='build/planes':a.exe='build/mirror'
    if not hasattr(os,'sched_getaffinity'):fixed=True
    need(0<a.chunk<=a.limit<=10**12 and 0<a.jobs<=256 and 0<a.width<=225,'invalid budget')
    ignored=set()
    queue=pool_stream.PairQueue(paired)
    earlier={}
    exporter=getattr(a,'policy_exporter','build/export_offset')
    if getattr(a,'earlier',None):
        need(paired and t in (31,33),'earlier hints require a paired pool at 31 or 33')
        earlier=pool_stream.earlier_sources((r for src in a.earlier for r in records(src)),t)
    siblings={}
    if getattr(a,'siblings',None):
        need(paired,'sibling hints require policy-enabled workers')
        for src in a.siblings:
            for r in records(src):
                if (r.get('through')==t and r.get('result')=='SAFE' and r.get('verified_nodes',0)>0
                    and Path(r['certificate']).is_file()):
                    q=parsed(r['head'])
                    if len(q)%2 and legal(q):
                        siblings.setdefault(q[:-1],[]).append((q,r))
    for folder in a.prev:
        for r in records(folder):
            if (r.get('result')=='SAFE' and r.get('through')==t and r.get('verified_nodes',0)>0
              and Path(r['certificate']).is_file() and len(r['head'].split())%2):
                q=parsed(r['head'])
                ignored.add(address(q))
                queue.offer(q,r)
    exclude=pool_stream.excluded_prefixes(getattr(a,'exclude_below',None),t)
    todo=tasks(json.loads(a.plan.read_bytes()),t,ignored,exclude)
    feed=Supplements(getattr(a,'extend_dir',None),t,ignored|set(map(address,todo)),exclude)
    sources=pool_stream.SplitInputs(getattr(a,'follow',[]),t,feed.known,getattr(a,'max_gap',0),exclude=exclude)
    for i,q in enumerate(todo):queue.append(i,q)
    path=a.out/'pieces';path.mkdir(parents=True,exist_ok=False)
    atomic(a.out/'queued.txt',''.join(encode(q)+'\n'for q in todo).encode())
    cfg=dict(LIVE_CEILING=1,FRESH=1,EDGE_DEPTH=6,SPILL_EDGES=1,CBITS=a.bits,POLICY=a.policy,
             SLICE_K=5,WHITE_ROOT=a.top,WHITE_NEXT=a.width,SLICE=a.slice,SCOUT_N=6,SCOUT_DIV=5,
             PIVOT_LOG=1,LATE_WIDTH=a.late,LATE_K=7,LATE_VIRTUAL=1)
    cfg.update(ledger_options(a.prev,getattr(a,'ledger_mode','auto'),getattr(a,'ledger_scale',1)))
    for k in ('survivors','losses','black_guide','advice','bank'):
        val=getattr(a,k)
        if val:cfg[k.upper()]=str(val.resolve(strict=True))
    if a.probe:cfg.update(PRECHECK_BUDGET=a.probe,PRECHECK_LAYERS=2)
    cap=min(len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else (os.cpu_count()or 1),a.cpus)
    need(cap>0,'positive CPU budget')
    opt=dict(end=t,jobs=a.jobs,cap=a.limit,chunk=a.chunk,cpu=cap,width=a.width,settings=cfg,paired=paired,fixed_slots=fixed,streams=len(sources.open),excluded_prefixes=sorted(encode(q) for q in exclude),max_gap=sources.ceiling,
        solver=digest(Path(a.exe).read_bytes()),size=len(todo),plan=digest(a.plan.read_bytes()))
    if earlier:opt.update(earlier_positions=len(earlier),exporter=digest(Path(exporter).read_bytes()))
    atomic(path/'settings.json',json.dumps(opt).encode())
    lock=threading.Lock();start=time.monotonic()
    totals=Counter();sent=0;done=0
    with ExitStack()as stack:
        f=stack.enter_context((path/'trials.jsonl').open('x'))
        log=stack.enter_context((a.out/'pulses.jsonl').open('x'))
        mix=stack.enter_context((a.out/'slots.jsonl').open('x'))
        def pulse(i,kind,n):
            with lock:
                print(json.dumps([round(time.time(),4),i,kind,n],separators=(',',':')),file=log,flush=True)
        engines=stack.enter_context(Engines())
        def job(index,q,donor):
            tls=engines.get(t,a,cfg)
            sib=False
            prior=earlier.get(address(q)) if earlier else None
            if prior is not None:donor=prior
            if donor is None and q[:-1] in siblings:
                from nearby import score
                choices=[(score(s,q,r['body_bytes']),s,r) for s,r in siblings[q[:-1]]
                         if s!=q and r['reply']!=encode(q[-1:])]
                if choices:
                    _,s,r=min(choices,key=lambda x:x[0])
                    donor=s,r['certificate'],r['sha256']
                    sib=True
            extra=pool_stream.policy(tls.worker,q,donor,t,sibling=sib,earlier=prior is not None,
                                     exporter=exporter)if paired else {}
            if sib:extra['sibling']=True
            token=digest(bytes([t])+bytes(q))+'.gz'
            seed=pool_stream.read_seed(a.prev,token)
            def grow(old,k,size):
                pulse(index,'yield',old)
                return min(a.limit,old+a.chunk)if old<a.limit else 0
            pulse(index,'start',0)
            r,body=tls.worker.search(q,resume=grow,seed=seed)
            r['resumed_bytes']=len(seed) if seed else 0
            if paired:
                r.update(extra)
                r.update(pool_stream.report(tls.worker))
            pulse(index,'return',r['visits'])
            need(r['visits']<=a.limit+1,'excess work')
            r.update(budget=a.limit,index=index)
            if body is not None:
                accept(r,body,tls.judge,q,path/'proofs')
                need(r['result'] in ('SAFE','WHITE_WIN'),'failed to replay')
            else:
                atomic(path/'ledger'/token,gzip.compress(tls.worker.journal(),compresslevel=1,mtime=0))
            pulse(index,'finish',r['visits'])
            return r
        print('queued',len(todo),'max',a.jobs,'cores',cap,flush=True)
        target=min(a.jobs,cap) if fixed else min(6,a.jobs)
        futures=set();tick=os.sysconf('SC_CLK_TCK')
        prev=system() if not fixed else (time.monotonic(),0)
        with ThreadPoolExecutor(max_workers=a.jobs)as pool:
            last_feed=-1e10;sealed=feed.path is None and not sources.open
            while not sealed or done<len(todo):
                if not sealed and time.monotonic()-last_feed>=1:
                    new,plans_done=feed.pull()
                    add,splits_done=sources.pull()
                    new.extend(add);sealed=plans_done and splits_done
                    last_feed=time.monotonic()
                    if new:
                        for i,q in enumerate(new,len(todo)):queue.append(i,q)
                        todo.extend(new)
                        atomic(a.out/'queued.txt',''.join(encode(q)+'\n'for q in todo).encode())
                        print('extended',len(new),'total',len(todo),flush=True)
                    if sealed and done==len(todo):break
                if time.monotonic()-prev[0]>=1.7:
                    if fixed:
                        prev=(time.monotonic(),0);queued=None;busy=None;target=min(a.jobs,cap)
                    else:
                        now=system()
                        busy=(now[1]-prev[1])/tick/(now[0]-prev[0]);prev=now
                        queued=int(Path('/proc/stat').read_text().split('procs_running ')[1].split()[0])
                        target=adjust(target,len(futures),busy,cap,a.jobs,queued)
                    # Never discard a pending certificate or cancel a live worker.
                    if shutil.disk_usage(a.out).free<8*2**30:target=1
                    s=dict(time=round(time.time()),used=round(busy,2)if busy is not None else None,ceiling=cap,active=len(futures),
                        slots=target,issued=sent,done=done,waiting=len(todo)-sent,verified=totals['SAFE'],runnable=queued)
                    print(json.dumps(s,separators=(',',':')),file=mix,flush=True)
                    atomic(a.out/'load.json',json.dumps(s).encode())
                need(len(queue)==len(todo)-sent,'queue lost work')
                while len(futures)<target and queue:
                    futures.add(pool.submit(job,*queue.pop()));sent+=1
                if not futures:
                    time.sleep(.25)
                    continue
                complete,futures=wait(futures,timeout=.55,return_when=FIRST_COMPLETED)
                for future in complete:
                    r=future.result()
                    queue.complete(r['index'],r)
                    print(json.dumps(r,separators=(',',':')),file=f,flush=True)
                    done+=1;totals[r['result']]+=1
                    for attr in ('visits','cpu','verified_nodes','edge_hits','attack_cuts','survivor_hits','black_hints','probe_cost','mirror_hits','virtual_hits'):
                        totals[attr]+=r.get(attr,0)
                    if done%8==0 or done==len(todo):
                        print(done,'of',len(todo),'safe',totals['SAFE'],'slots',target,round(time.monotonic()-start,2),flush=True)
    need(done==len(todo) and sent==done,'incomplete run')
    s=dict(issued=sent,elapsed=round(time.monotonic()-start,4),totals=totals,paired=queue.stats,splits=sources.stats)
    atomic(a.out/'summary.json',json.dumps(s).encode())
    print('finished',s,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('end',type=int,choices=(29,31,33))
    p.add_argument('plan',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--prev',nargs='+',type=Path,default=[])
    p.add_argument('--extend-dir',type=Path,help='optional stream of plan-*.json inputs, ended by SEALED')
    p.add_argument('--exe',default='build/planes')
    p.add_argument('--paired',action='store_true',help='feed successful diagonal strategies to their mates')
    p.add_argument('--siblings',nargs='+',type=Path,help='ordering from verified siblings with the same parent')
    p.add_argument('--earlier',nargs='+',type=Path,
                   help='White move proposals from the same position two plies earlier in horizon, never a cut')
    p.add_argument('--policy-exporter',default='build/export_offset',
                   help='use the export_offset binary built with the same capacity as mirror')
    p.add_argument('--ledger-mode',choices=['auto','fixed','refresh'],default='auto',
                   help='replace low-value fragments on resume, or explicitly choose the cache policy')
    p.add_argument('--ledger-scale',type=int,choices=range(1,9),default=1,
                   help='retained fragment budget per process in units of 48 MiB and 49152 entries')
    p.add_argument('--fixed-slots',action='store_true',help='use min(jobs, cpus), e.g. for a local shard')
    p.add_argument('--follow',type=Path,nargs='+',default=[],help='finite split_live directories to consume as partials arrive')
    p.add_argument('--exclude-below',type=Path,help='skip descendants of these White histories during dispatch only')
    p.add_argument('--max-gap',type=int,default=0,help='hold back wide live plans, 0 for no bound')
    for k in ('survivors','losses','bank','advice','black-guide'):p.add_argument('--'+k,type=Path)
    for k,v in dict(bits=16,width=16,top=32,policy=9,late=24,limit=65000000,chunk=3000000,
                    slice=2350000,cpus=128,jobs=96,probe=0).items():p.add_argument('--'+k,type=int,default=v)
    run(p.parse_args())
