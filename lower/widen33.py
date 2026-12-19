"""Incremental Black-fifth widening. Run a frozen benchmark or a new explicit batch.
The planner does not infer a parent proof from a narrow search. Use join33.py
to assemble and recheck all 221 obligations, including exact transpositions.
SPDX-License-Identifier: GPL-3.0-only
"""
import late_config,restart
import hashlib,argparse,json,time,threading,os,gzip
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from contextlib import ExitStack
from pathlib import Path
from defense import Worker,Replay,accept,parsed,encode,need,digest,atomic,header
from queue33 import rows,proofrows
from agenda33 import Frontier,graph,ranks_from,history_from,signature
from live.agenda77 import Agenda
def file_digest(path):
    # The read-only search tables can be many times larger than a job.
    h=hashlib.sha256()
    with Path(path).open('rb') as src:
        for block in iter(lambda:src.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()

def export_fixed(d,record):
    # Drop every trial outcome, cost, and verifier measurement from the job file.
    old=json.loads(Path(record).read_text());heads={}
    for name in ('repair33a','repair33b'):
        for r in sorted(rows(Path(d)/name/'trials.jsonl'),key=lambda r:r['id']):
            q=parsed(r['head']);heads.setdefault(signature(q,33).hex(),encode(q))
    jobs={k:heads[k] for k,*rest in old['jobs']}
    return dict(order=old['order'],priority=old['priority'],available=jobs)
def frame(obj):
    seq={tuple(bytes.fromhex(h)):tuple(bytes.fromhex(k)for k in s)for h,s in obj['order'].items()}
    prior={bytes.fromhex(h):int(n) for h,n in obj['priority'].items()}
    tasks={bytes.fromhex(k):parsed(h) for k,h in obj['available'].items()}
    need(all(signature(q,33)==k for k,q in tasks.items()),'wrong task key')
    for q,s in seq.items():
        need(len(s)==len(set(s))and set(s)<={signature(q+(b,),33)for b in range(225)if b not in q},'wrong edge')
    return seq,tasks,prior
def subset(tasks,paths,end):
    requested={}
    for path in paths:
        cfg=path.parent/'settings.json'
        if path.name=='deferred.txt'and cfg.is_file():
            need(json.loads(cfg.read_text())['end']==end,'debt at a different horizon')
        for line in path.read_text().splitlines():
            q=parsed(line)
            need(q[:2]==parsed('H8 H9') and len(q)==5,'bad job prefix')
            k=signature(q,end)
            if k in tasks:requested[k]=tasks[k]
    return requested
def stamp(path):
    st=path.stat()
    return [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns]
def existing(d,end,catalog=None):
    """A scheduling shortcut only. join33 still verifies all bytes and full roots."""
    # Skip only exact nodes whose file matches the recorded replay and horizon.
    # The complete assembled parent is independently rechecked by join33.
    if d is None:return set()
    done=set();old={};updated={};hits=0;reads=0
    if catalog and catalog.exists():
        meta=json.loads(catalog.read_text())
        need(meta.get('format')=='h9-catalog-1','not a scheduling catalog')
        if meta['through']==end:old=meta['index']
    for q,r in proofrows(d,end):
        k=signature(q,end)
        if k in done:continue
        path=Path(r['certificate'])
        token=r['sha256']
        need(r.get('verified_nodes',0)>0 and len(token)==64,'historical replay missing')
        before=stamp(path)
        entry=[bytes(q).hex(),*before]
        if old.get(token)==entry:
            hits+=1
        else:
            reads+=1
            data=gzip.decompress(path.read_bytes())
            v,t,s,_=header(data)
            need(v==b'H35c'and t==end and q==s[:-1] and stamp(path)==before and
                digest(data)==token,'historical proof is missing or corrupt')
        updated[token]=entry
        done.add(k)
    if catalog:
        if old!=updated or not catalog.is_file():
            atomic(catalog,(json.dumps(dict(format='h9-catalog-1',through=end,index=updated),
                    separators=(',',':'))+'\n').encode())
        print('catalog',hits,'unchanged',reads,'read',flush=True)
    return done
class Fixed:
    def __init__(self,seq,available):
        users=defaultdict(set)
        for q,s in seq.items():
            for k in s:users[k].add(q)
        self.jobs=sorted(available,key=lambda k:(min(len(seq[q])for q in users[k]),-len(users[k]),k),reverse=True)
    def next(self):return self.jobs.pop()if self.jobs else None
    def observe(self,k,ok):pass
def run(a):
    first=time.monotonic()
    need(not a.catalog or a.evidence,'catalog requires an evidence directory')
    if a.fixture:
        need(a.end==33 and not a.evidence and not a.roots,'incompatible fixture flags')
        seq,tasks,prior=frame(json.loads(a.fixture.read_text()))
    else:
        need(a.ranks and a.roots,'supply roots and ranking')
        parents=[parsed(q)for q in a.roots.read_text().splitlines()]
        need(parents and len(set(parents))==len(parents)and all(q[:2]==parsed('H8 H9')and
              len(q)==len(set(q))==4 for q in parents),'invalid parents')
        seq,tasks,prior=graph(parents,ranks_from(a.ranks),
             history_from(a.history)if a.history else {},a.end,existing(a.evidence,a.end,a.catalog),a.order)
    if a.only:
        tasks=subset(tasks,a.only,a.end)
        need(not a.focus,'choose a focus round or explicit follow-up inputs')
    caps=tuple(map(int,a.caps.split(',')))
    need(caps and tuple(sorted(set(caps)))==caps and 0<caps[0]<=caps[-1]<=10**12,'bad caps')
    need(a.jobs>0 and a.verify>0 and 0<a.width<=225 and a.max_tasks>=0,'bad settings')
    retries=dict(zip(caps,caps[1:]))
    debt={q:set(s)for q,s in seq.items()};users=defaultdict(set)
    for q,keys in debt.items():
        for k in keys:users[k].add(q)
    need(not a.focus or a.rule in ('history','cluster','spread'),'focus requires a live frontier')
    sched=(Fixed(seq,tasks)if a.rule=='fixed'else Agenda(debt,tasks)if a.rule=='v77'else
          Frontier(seq,tasks,prior,rule=a.rule,focus=a.focus,fill=a.fill))
    cfg=dict(tasks=len(tasks),dependencies=sum(map(len,debt.values())),parents=len(seq),
        eligible=sum(s<=tasks.keys()for s in debt.values()),caps=caps,jobs=a.jobs,verify=a.verify,
        width=a.width,end=a.end,rule=a.rule,order='fixture'if a.fixture else a.order,
        slice=a.slice,bits=a.bits,focus=a.focus,journal=a.journal,seeded=bool(a.seed),
        input_key=digest(b''.join(sorted(tasks))))
    if getattr(a,'pulse',False):cfg['pulse']=True
    if getattr(a,'edge_factor',1)>1:cfg['edge_factor']=a.edge_factor
    keep=getattr(a,'edge_keep',1);others=getattr(a,'older',[])
    need(not others or a.seed,'extra journal roots require a primary seed')
    if keep>1:cfg['edge_keep']=keep
    if others:cfg['extra_prior']=len(others)
    if a.trim:cfg['trim']=True
    if a.fill:cfg['fill']=True
    if a.top_width or a.next_width or a.scout_n!=3 or a.scout_div or a.trace_root:
        cfg.update(white_root=a.top_width,white_next=a.next_width,scout_n=a.scout_n,scout_div=a.scout_div,trace_root=a.trace_root)
    if getattr(a,'losses',None):cfg['attack_sha256']=file_digest(a.losses)
    if a.advice:cfg['advice_sha256']=file_digest(a.advice)
    if a.near:cfg['near']=a.near
    if getattr(a,"black_guide",None):cfg["black_order"]=file_digest(a.black_guide)
    if late_config.settings(a):cfg['late']=late_config.settings(a)
    retry_half=getattr(a,'retry_half',False)
    if retry_half:
        need(a.journal and caps[0]<caps[-1]//2 and late_config.settings(a),'retry requires late policy, journal and intermediate caps')
        cfg['retry_half']=True
    if getattr(a,'bank',None):cfg['bank_sha256']=file_digest(a.bank)
    if a.policy!=9:cfg['policy']=a.policy
    cfg['plan_seconds']=round(time.monotonic()-first,6)
    print(json.dumps(cfg),flush=True)
    if not a.execute or not tasks:return cfg
    need(a.out is not None,'output directory required')
    a.out.mkdir(exist_ok=False,parents=True)
    cfg.update(solver=digest(Path(a.exe).read_bytes()),checker=digest(Path(a.checker).read_bytes()))
    atomic(a.out/'settings.json',(json.dumps(cfg,indent=1)+'\n').encode())
    local=threading.local();lock=threading.Lock();start=time.monotonic()
    timeline=[];totals=Counter();complete=0;launched=0
    target=min(a.max_tasks or len(tasks),len(tasks))
    with ExitStack()as ses:
        out=ses.enter_context((a.out/'trials.jsonl').open('x'))
        monitor=ses.enter_context((a.out/'pulses.jsonl').open('x')) if cfg.get('pulse') else None
        def mark(i,kind,value=0):
            if monitor:
                with lock:
                    print(json.dumps([round(time.time(),4),i,kind,value],separators=(',',':')),file=monitor,flush=True)
        def search(k,i):
            if not hasattr(local,'worker'):
                cfg=dict(LIVE_CEILING=1,FRESH=1,CBITS=a.bits)
                if getattr(a,'losses',None):cfg['LOSSES']=str(a.losses.resolve())
                if getattr(a,"black_guide",None):cfg["BLACK_GUIDE"]=str(a.black_guide.resolve())
                cfg.update(late_config.settings(a))
                if getattr(a,'bank',None):cfg['BANK']=str(a.bank.resolve())
                if a.advice:cfg['ADVICE']=str(a.advice.resolve())
                if a.near:cfg['NEAR']=a.near
                cfg.update(POLICY=a.policy,WHITE_ROOT=a.top_width,WHITE_NEXT=a.next_width,SCOUT_N=a.scout_n,SCOUT_DIV=a.scout_div)
                if keep>1:cfg['EDGE_KEEP']=keep
                if a.trim:cfg['TRIM_EDGES']=1
                if getattr(a,'edge_factor',1)>1:cfg['EDGE_FACTOR']=a.edge_factor
                if a.trace_root:cfg['PIVOT_LOG']=1
                if a.journal or a.seed:cfg.update(SPILL_EDGES=1,EDGE_DEPTH=5)
                if a.slice:cfg.update(SLICE=a.slice,SLICE_K=7)
                with lock:
                    local.worker=ses.enter_context(Worker(a.end,caps[0],a.width,a.exe,cfg))
                    local.backup=None
                    if retry_half:
                        plain={k:v for k,v in cfg.items()if not k.startswith('LATE_')}
                        local.backup=ses.enter_context(Worker(a.end,caps[0],a.width,a.exe,plain))
            q=tasks[k];seed=None
            # Exact orientation only. A rotated fragment needs its own rebind.
            token=digest(bytes([a.end])+bytes(q))
            if others:
                from ledger_union import seed as merged
                seed=merged(q,a.end,[a.seed,*others],keep)
            elif a.seed:
                f=a.seed/'ledger'/(token+'.gz')
                if f.is_file():seed=gzip.decompress(f.read_bytes())
            mark(i,'start')
            r,cert,used=restart.trial(q,local.worker,local.backup,caps,seed,lambda n:mark(i,'yield',n))
            mark(i,'return',r['visits'])
            if cert is None and (a.journal or a.seed):
                ledger=used.journal()
                if a.journal:
                    atomic(a.out/'ledger'/(token+'.gz'),gzip.compress(ledger,compresslevel=1,mtime=0))
                    r['saved_bytes']=len(ledger)
            need(r['visits']<=caps[-1]+1,'over budget')
            r.update(id=i,arm=a.rule)
            return k,r,cert
        def check(reply):
            k,r,data=reply
            if not hasattr(local,'checker'):
                with lock:local.checker=ses.enter_context(Replay(a.checker))
            accept(r,data,local.checker,tasks[k],a.out/'proofs')
            need(r['result']=='SAFE','unsupported result')
            return k,r,None
        with ThreadPoolExecutor(max_workers=a.jobs)as solvers,ThreadPoolExecutor(max_workers=a.verify)as checks:
            compute=set();replay=set()
            while launched<target or compute or replay:
                while launched<target and len(compute)<a.jobs and len(replay)<a.jobs+3*a.verify:
                    k=sched.next()
                    if k is None:break
                    launched+=1
                    compute.add(solvers.submit(search,k,launched))
                if not (compute or replay)and a.focus:
                    need(not sched.busy and all(sched.users[k].isdisjoint(sched.viable)for k in sched.pending),'work still available')
                    break
                need(compute or replay,'scheduler stalled')
                ready,_=wait(compute|replay,return_when=FIRST_COMPLETED)
                for f in ready:
                    k,r,data=f.result()
                    if f in compute:
                        compute.remove(f)
                        if data is not None:
                            replay.add(checks.submit(check,(k,r,data)));continue
                    else:replay.remove(f)
                    ok=r['result']=='SAFE'
                    mark(r['id'],'done',r['visits'])
                    sched.observe(k,ok)
                    totals[r['result']]+=1;complete+=1
                    for field in ('visits','cpu','pauses','replay_seconds','old_edges','loaded','saved_bytes','restarted','attack_cuts','black_hints'):
                        totals[field]+=r.get(field,0)
                    r['elapsed']=round(time.monotonic()-start,6)
                    if ok:
                        for q in sorted(users[k]):
                            debt[q].remove(k)
                            if not debt[q]:
                                timeline.append(dict(head=encode(q),seconds=r['elapsed'],completed=complete,visits_returned=totals['visits']))
                    print(json.dumps(r),file=out,flush=True)
                    if complete%100==0:print(complete,'checked child sets',len(timeline),'seconds',r['elapsed'],flush=True)
    remaining={encode(q):len(s)for q,s in debt.items()if s}
    if a.focus:
        deferred=sorted(sched.pending)
        need(len(deferred)+complete==len(tasks),'lost deferred jobs')
        atomic(a.out/'deferred.txt',''.join(encode(tasks[k])+'\n'for k in deferred).encode())
    need((a.focus or complete==target) and complete==launched and len(seq)==len(timeline)+len(remaining),'unaccounted work')
    if a.fill:totals['pulled_forward']=getattr(sched,'loans',0)
    report=dict(issued=launched,not_issued=len(tasks)-launched,elapsed=round(time.monotonic()-start,5),including_setup=round(time.monotonic()-first,5),
                totals=totals,ready_to_join=len(timeline),timeline=timeline,pending=remaining)
    atomic(a.out/'summary.json',(json.dumps(report,indent=1)+'\n').encode())
    print({k:v for k,v in report.items()if k not in ('timeline','pending')},flush=True)
    return report
def parser():
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('fixture','out','history','evidence','roots','ranks','seed','catalog'):p.add_argument('--'+x,type=Path)
    p.add_argument('--top-width',type=int,default=0,choices=range(226),metavar='K')
    p.add_argument('--next-width',type=int,default=0,choices=range(226),metavar='K')
    p.add_argument('--scout-n',type=int,default=3,choices=range(1,226),metavar='K')
    p.add_argument('--scout-div',type=int,default=0,choices=range(129),metavar='K')
    p.add_argument('--trace-root',action='store_true')
    p.add_argument('--bank',type=Path)
    p.add_argument('--retry-half',action='store_true',help='at half budget, retry without the wider late pass and import completed edges')
    p.add_argument('--black-guide',type=Path,help='try suggested Black attacks first, still prove every response')
    p.add_argument('--losses',type=Path,help='optional negative ordering table from attack_graph, never positive evidence')
    p.add_argument('--advice',type=Path,help='advisory moves, never certificates')
    p.add_argument('--near',type=int,default=0,choices=range(0,18))
    p.add_argument('--policy',type=int,default=9,choices=range(16))
    p.add_argument('--only',type=Path,nargs='+',help='restrict this batch to listed B5 jobs, e.g. deferred.txt')
    p.add_argument('--execute',action='store_true')
    p.add_argument('--journal',action='store_true')
    p.add_argument('--pulse',action='store_true',help='record actual budget crossings without interrupting a solver')
    p.add_argument('--older',type=Path,nargs='+',default=[])
    p.add_argument('--edge-keep',type=int,default=1,choices=range(1,9))
    p.add_argument('--edge-factor',type=int,default=1,choices=range(1,9),help='in-memory edge cache multiplier; stored journals stay within the old size limit')
    p.add_argument('--trim',action='store_true',help='rank fragments when a restart journal reaches capacity')
    p.add_argument('--fill',action='store_true',help='allow idle workers to take the next unsent ordered item')
    p.add_argument('--focus',action='store_true',help='defer jobs that cannot complete a parent in this batch')
    p.add_argument('--max-tasks',type=int,default=0)
    p.add_argument('--end',type=int,choices=[27,29,31,33],default=33)
    p.add_argument('--caps',default='2600000,5200000,10000000')
    p.add_argument('--width',type=int,default=3);p.add_argument('--bits',type=int,default=15)
    p.add_argument('--jobs',type=int,default=6);p.add_argument('--verify',type=int,default=2)
    p.add_argument('--slice',type=int,default=0)
    p.add_argument('--rule',choices=['fixed','history','cluster','spread','v77'],default='history')
    p.add_argument('--order',choices=['best8prior','expensive27','v74','coordinate'],default='best8prior')
    p.add_argument('--exe',default='build/advance');p.add_argument('--checker',default='build/replay')
    return late_config.flags(p)
if __name__=='__main__':run(parser().parse_args())
