"""Split expensive actual Black decisions, then verify the complete witness.
The plan contains a generic response and a sorted list of exceptions. No
result is trusted until the checker has independently recomputed that list.
SPDX-License-Identifier: GPL-3.0-only
"""
import late_config
import argparse, json, time, heapq, sys, tempfile
from pathlib import Path
from threading import local, Lock
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import ExitStack
from collections import Counter
from defense import Worker, Replay, accept, accept_blocks, parsed, encode, atomic, digest, header, need
from reference import judge, OK, FIVE
from resident import costs
from split_seed import Partition
from share_moves import Decisions

def plan(data,end,q):
    h,payload=data.split(b'\n',1)
    tag,*fields=h.split()
    need(tag==b'H35p' and list(map(int,fields))==[end,len(q),*q] and payload,'bad plan')
    n=payload[0];todo=tuple(payload[1:1+n])
    need(n==len(todo)and tuple(sorted(set(todo)))==todo and all(b not in q and b<225 for b in todo),'invalid exceptions')
    return payload[1+n:],todo

class Assembly:
    def __init__(self,q,end,threshold=4*1024**2):
        self.q=q;self.end=end;self.parts={};self.fails=[]
        self.ledger=Counter();self.todo=None;self.base=None;self.direct=None
        self.spool=None;self.threshold=threshold;self.total=0
    def store(self,b,chunk):
        self.parts[b]=(self.spool.tell(),len(chunk))
        self.spool.write(chunk)
        self.total+=len(chunk)
    def blocks(self):
        for key in (-1,*self.todo):
            offset,n=self.parts[key];self.spool.seek(offset)
            while n:
                block=self.spool.read(min(n,1<<18))
                need(block,'short temporary proof')
                n-=len(block);yield block
    def close(self):
        if self.spool is not None:self.spool.close()
    def record(self,r):
        for k in ('visits','cpu','hits','symmetry','bank','reuse_bytes','deferred','alternate','near','one','fork','pair'):
            self.ledger[k]+=r.get(k,0)
    def init(self,data):
        base,self.todo=plan(data,self.end,self.q)
        self.spool=tempfile.SpooledTemporaryFile(max_size=self.threshold)
        self.store(-1,base)
        black=sum(1<<b for b in self.q[::2]);white=sum(1<<w for w in self.q[1::2])
        for b in self.todo:
            rule=judge(black,white,b)[0]
            need(rule!=FIVE,'immediate Black win in planned exceptions')
            if rule!=OK:self.store(b,bytes((254,)))
            else:yield b
    def append(self,b,data):
        need(b in self.todo and b not in self.parts,'unexpected branch')
        v,t,path,proof=header(data)
        need(v==b'H35c' and t==self.end and path[:-1]==self.q+(b,),'child header mismatch')
        self.store(b,bytes((path[-1],))+proof)
    def failure(self,b,r):
        self.fails.append(dict(black=b,result=r['result'],obstacle=r['obstacle'],visits=r['visits']))
    def ready(self):
        return self.todo is None or len(self.parts)+len(self.fails)==len(self.todo)+1
    def finalize(self,replay,folder):
        need(self.ready(),'unfilled exceptions')
        rec=dict(self.ledger,head=encode(self.q),through=self.end,exceptions=len(self.todo or ()),
                 failures=self.fails,split=self.todo is not None)
        try:
            if self.fails:
                if folder is not None and self.todo is not None:
                    import gzip
                    path=folder.parent/'partial'/('-'.join(encode(self.q).split())+'.gz')
                    path.parent.mkdir(exist_ok=True)
                    with gzip.open(path.with_suffix('.tmp'),'wb',compresslevel=1)as f:
                        f.write((json.dumps(dict(through=self.end,q=self.q,todo=self.todo,parts=self.parts,failures=self.fails))+'\n').encode())
                        self.spool.seek(0)
                        for chunk in iter(lambda:self.spool.read(262144),b''):f.write(chunk)
                    path.with_suffix('.tmp').replace(path)
                    rec['partial']=path.name
                rec['result']='LIMIT'if any(r['result']=='LIMIT'for r in self.fails)else 'UNKNOWN'
                return rec
            if self.todo is not None:
                rec['spooled']=self.total>self.threshold
                return accept_blocks(rec,self.q,self.total,self.blocks(),replay,folder)
            data=self.direct
            rec.update(result='CANDIDATE',sha256=digest(data),body_bytes=len(header(data)[3]))
            return accept(rec,data,replay,self.q,folder)
        finally:self.close()

def run(a):
    mirror_source=getattr(a,'offset_from',None)
    if mirror_source is not None:
        from offset_split import propose
        need((mirror_source/'report.json').is_file(),'unprepared offset hints')
    # Optional triage is confined to a single proposed White move. Pending
    # Black moves remain explicit obligations, including every untried move.
    stop_after=getattr(a,'pause_after',0)
    move_map=getattr(a,'shorter_hints',None)
    need(stop_after>=0 and not (move_map and mirror_source),'conflicting split settings')
    saved=None
    if getattr(a,'proven_from',None):
        from stored_reply import ProvenReplies
        saved=ProvenReplies(a.proven_from,a.through)
    seeds=[parsed(s)for s in a.input.read_text().splitlines()if s.strip()]
    need(seeds and len(set(seeds))==len(seeds)and 0<=a.split<=len(seeds),'invalid partition')
    need(a.through%2 and a.through<=35 and all(len(q)%2==0 and a.through-len(q)>=11 for q in seeds),'invalid depth')
    need(min(a.jobs,a.verify,a.limit,a.memory_mib)>0,'invalid resources')
    planner_limit=getattr(a,'plan_limit',0) or a.limit
    need(planner_limit>0,'invalid planner budget')
    prior=costs(a.prev)
    ordered=sorted(seeds,key=lambda q:-prior.get(encode(q),0))
    todo=[];jobs={};n=0;t0=time.monotonic()
    banks={};reused=0
    shared=Decisions(a.through,getattr(a,'shared',128)<<20)
    flags=dict(POLICY=a.policy,TAIL=a.tail,CACHE=4,CBITS=a.bits,FOLD=a.fold,PERSIST=int(not a.isolated),
               NEAR=a.near,SLICE=a.slice,SLICE_K=a.slice_k)
    flags.update(late_config.settings(a))
    if move_map:
        from mirror_trials import MAGIC
        blob=move_map.read_bytes()
        need(blob[:8]==MAGIC and (len(blob)-8)%9==0,'invalid optional move map')
        flags.update(MIRROR_POLICY=str(move_map),MIRROR_FAST=1)

    if a.local_width:flags.update(WHITE_ROOT=a.local_width,SCOUT_N=5,SCOUT_DIV=6,PIVOT_LOG=1)
    if a.bank:flags['BANK']=str(a.bank)
    if a.advice:flags['ADVICE']=str(a.advice)
    if getattr(a,'losses',None):flags['LOSSES']=str(a.losses.resolve())
    fallback=getattr(a,'explicit_fallback',False)
    retain=getattr(a,'save_work',False)
    a.out.mkdir(exist_ok=True,parents=True)
    info=dict(width=a.width,repurposed=bool(a.journal_from),through=a.through,positions=len(seeds),splits=a.split,jobs=a.jobs,verify=a.verify,
        flags=flags,limit_per_piece=a.limit,limit_per_plan=planner_limit,exe=digest(Path(a.exe).read_bytes()),
        memory_mib_per_split=a.memory_mib,replay=digest(Path(a.checker).read_bytes()),input_sha=digest(a.input.read_bytes()),
        ordering=digest(a.prev.read_bytes())if a.prev else None)
    if stop_after:info['pause_after']=stop_after
    if move_map:info['hints_sha']=digest(blob)
    pending_count=0
    if saved is not None:info['proven_sources']=saved.sources
    if fallback:info['explicit_fallback']=True
    if retain:info['save_work']=True
    if mirror_source is not None:info['offset_source']=digest((mirror_source/'report.json').read_bytes())
    def schedule(prio,task):
        nonlocal n
        n+=1;heapq.heappush(todo,(prio,n,task))
    for i,q in enumerate(ordered):
        jobs[i]=Assembly(q,a.through,a.memory_mib*1024**2)
        schedule((0 if i<a.split else 2,i,0),(i,-2 if i<a.split else -1,q))
    init=Lock();tls=local()
    with ExitStack()as pool:
        if saved is not None:reader=pool.enter_context(Replay(a.checker,a.cross))
        detail=pool.enter_context((a.out/'jobs.jsonl').open('x',buffering=1))
        report=pool.enter_context((a.out/'roots.jsonl').open('x'))
        atomic(a.out/'settings.json',(json.dumps(info,indent=1)+'\n').encode())
        def construct(task):
            i,b,q=task
            name='planner'if b==-2 else 'worker'
            if not hasattr(tls,name):
                cfg={**flags,'PLAN_ROOT':int(b==-2)}
                if b>=0 and mirror_source is not None:
                    tls.offdir=Path(pool.enter_context(tempfile.TemporaryDirectory(prefix='offset-')))
                    tls.offcheck=pool.enter_context(Replay(a.checker))
                    cfg.update(MIRROR_POLICY=tls.offdir/'guide',MIRROR_REPORT=tls.offdir/'report',MIRROR_FAST=1)
                if b==-2:cfg['CBITS']=a.bits if planner_limit>a.limit else min(a.bits,13)
                if b>=0 and (a.journal_from or retain):cfg.update(SPILL_EDGES=1,EDGE_DEPTH=4)
                with init:
                    proc=pool.enter_context(Worker(a.through,planner_limit if b==-2 else a.limit,a.width,a.exe,cfg))
                    setattr(tls,name,proc)
            engine=getattr(tls,name)
            seed=banks[i].seed(b) if b>=0 and a.journal_from else None
            def generate():
                extra={}
                if mirror_source is not None:
                    extra=propose(mirror_source,tls.offdir/'guide',q,a.through,tls.offcheck)
                r,d=engine.search(q,seed=seed)
                if mirror_source is not None:
                    stats=(tls.offdir/'report').read_text().split()
                    need(len(stats)==3,'no mirror report')
                    r.update(**extra,mirror_hits=int(stats[1]),virtual_hits=int(stats[2]))
                return r,d
            if b>=0:r,d=shared.get(q,generate)
            else:r,d=engine.search(q,seed=seed)
            if b==-2 and fallback and r['result']=='LIMIT':
                # The generic compression attempt can use the entire budget
                # before visiting a real Black move. Restart just this plan
                # with all intersections explicit, preserving forced replies.
                if not hasattr(tls,'plain'):
                    with init:
                        tls.plain=pool.enter_context(Worker(a.through,a.limit,a.width,a.exe,
                            {**flags,'PLAN_ROOT':1,'CBITS':12},compress=False))
                initial=r
                r,d=tls.plain.search(q)
                r['expanded_plan']=initial['visits']
                for key in ('cpu','wall','visits','hits','attempts','expanded','explicit_trials','absorbed'):
                    r[key]=r.get(key,0)+initial.get(key,0)
            if b>=0 and (a.journal_from or retain) and d is None:
                buf=engine.journal()
                if retain and len(buf)>12:
                    import gzip
                    token=digest(bytes([a.through])+bytes(q))+'.gz'
                    atomic(a.out/'pieces/ledger'/token,gzip.compress(buf,compresslevel=1,mtime=0))
            return i,b,r,d
        def audit(root):
            if not hasattr(tls,'replay'):
                with init:tls.replay=pool.enter_context(Replay(a.checker,a.cross))
            return root.finalize(tls.replay,None if a.discard else a.out/'proofs')
        with ThreadPoolExecutor(max_workers=a.jobs)as search,ThreadPoolExecutor(max_workers=a.verify)as verify:
            active=set();checking=set();results=[]
            last=0;plan_done=0;plans_returned=0
            while todo or active or checking:
                while todo and len(active)<a.jobs and len(checking)<a.jobs+2*a.verify:
                    active.add(search.submit(construct,heapq.heappop(todo)[2]))
                ready,_=wait(active|checking,return_when=FIRST_COMPLETED)
                for f in ready:
                    if f in checking:
                        checking.remove(f);row=f.result()
                        row['elapsed']=round(time.monotonic()-t0,6)
                        results.append(row);report.write(json.dumps(row)+'\n');report.flush()
                        if len(results)%10==0:print('checked',len(results),'of',len(seeds),'elapsed',row['elapsed'],flush=True)
                        continue
                    active.remove(f);i,b,r,d=f.result();root=jobs[i]
                    root.record(r);last=time.monotonic()-t0
                    if d is None:
                        root.failure(b,r)
                        if stop_after and b>=0 and len(root.fails)==stop_after:
                            # The coordinator owns the queue. In-flight results
                            # still count. A paused node can never be finalized
                            # as SAFE, even if every in-flight child succeeds.
                            keep=[]
                            for entry in todo:
                                owner,move,_=entry[2]
                                if owner==i and move>=0:
                                    root.failure(move,dict(result='UNTRIED',obstacle='paused',visits=0))
                                    pending_count+=1
                                else:keep.append(entry)
                            todo[:]=keep
                            heapq.heapify(todo)

                    elif b==-2:
                        need(r['result']=='SPLIT','expected a partial plan')
                        if a.journal_from:
                            banks[i]=Partition.load(root.q,a.through,a.journal_from)
                        for p in root.init(d):
                            if a.journal_from and p in banks[i].proofs:
                                root.store(p,banks[i].proofs[p]);reused+=1;continue
                            if saved is not None:
                                doc=saved.get(root.q+(p,),reader)
                                if doc is not None:
                                    root.append(p,doc);reused+=1;continue
                            # Far-away moves often share the guide. Start at
                            # intersections with short distances to existing stones.
                            distance=min(max(abs(p%15-x%15),abs(p//15-x//15))for x in root.q)
                            schedule((1,distance,i),(i,p,root.q+(p,)))
                        plan_done+=1
                    elif b==-1:root.direct=d
                    else:root.append(b,d)
                    if b==-2:plans_returned+=1
                    # Count actual issued pieces after forbidden moves, reuse and plans.
                    # A partial denominator while a planner is outstanding is misleading.
                    detail.write(json.dumps(dict(r,elapsed=round(last,6),parent=i,branch=b,
                        returned=time.time(),planned_pieces=n-pending_count if plans_returned==a.split else None))+'\n')
                    if root.ready():
                        banks.pop(i,None);del jobs[i];checking.add(verify.submit(audit,root))
    need(not jobs and len(results)==len(seeds),'incomplete accounting')
    total=dict(info,shared_replies=shared.hits,shared_waits=shared.waits,reused_children=reused,seconds=round(time.monotonic()-t0,6),last_search=round(last,6),pieces=n-pending_count,
        planned=plan_done,status=Counter(r['result']for r in results),retained=not a.discard)
    for key in ('visits','cpu','replay_seconds','hits','symmetry','bank','reuse_bytes','deferred','alternate',
                'near','one','fork','pair','body_bytes','verified_nodes','fouls','grouped','white','explicit'):
        total[key]=round(sum(r.get(key,0)for r in results),6)
    if stop_after:total['untried']=pending_count
    if saved is not None:total['saved_replies']=dict(saved.stats)
    atomic(a.out/'summary.json',(json.dumps(total,indent=1)+'\n').encode())
    print(json.dumps(total),flush=True)
    return 0 if total['status']['SAFE']==len(seeds)else 1

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('through',type=int)
    p.add_argument('out',type=Path)
    p.add_argument('--width',type=int,default=10)
    p.add_argument('--policy',type=int,default=9)
    p.add_argument('--local-width',type=int,default=0)
    p.add_argument('--shared',type=int,default=128,help='MiB for equivalent real decisions within this batch')
    p.add_argument('--explicit-fallback',action='store_true')
    p.add_argument('--save-work',action='store_true')
    p.add_argument('--pause-after',type=int,default=0,
        help='after N unresolved children leave unstarted ones as explicit UNTRIED obligations')
    p.add_argument('--shorter-hints',type=Path,help='move ordering only, no external proof bytes')
    p.add_argument('--losses',type=Path)
    p.add_argument('--journal-from',type=Path)
    p.add_argument('--proven-from',type=Path,action='append',help='reuse and independently replay matching saved decisions at the same horizon. Repeat for multiple input folders.')
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--verify',type=int,default=2)
    p.add_argument('--split',type=int,required=True)
    p.add_argument('--limit',type=int,default=8000000)
    p.add_argument('--plan-limit',type=int,default=0,help='optional separate budget for a shared response to remote moves')
    p.add_argument('--memory-mib',type=int,default=4,help='spill threshold for each set of pieces')
    p.add_argument('--bits',type=int,default=15)
    p.add_argument('--tail',type=int,default=63)
    p.add_argument('--fold',type=int,default=5)
    p.add_argument('--prev',type=Path)
    p.add_argument('--bank',type=Path)
    p.add_argument('--offset-from',type=Path,help='source-only strategy fragments, requires build/mirror')
    p.add_argument('--advice',type=Path)
    p.add_argument('--near',type=int,default=0)
    p.add_argument('--slice',type=int,default=0)
    p.add_argument('--slice-k',type=int,default=7)
    p.add_argument('--isolated',action='store_true')
    p.add_argument('--exe',default='build/hold')
    p.add_argument('--checker',default='build/replay')
    p.add_argument('--cross',action='store_true')
    p.add_argument('--discard',action='store_true',help='timing only, discard after composite verification')
    sys.exit(run(late_config.flags(p).parse_args()))
