"""Split expensive actual Black decisions, then verify the complete witness.
The plan contains a generic response and a sorted list of exceptions. No
result is trusted until the checker has independently recomputed that list.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse, json, time, heapq, sys, tempfile
from pathlib import Path
from threading import local, Lock
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import ExitStack
from collections import Counter
from defense import Worker, Replay, accept, accept_blocks, parsed, encode, atomic, digest, header, need
from reference import judge, OK, FIVE
from resident import costs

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
    seeds=[parsed(s)for s in a.input.read_text().splitlines()if s.strip()]
    need(seeds and len(set(seeds))==len(seeds)and 0<=a.split<=len(seeds),'invalid partition')
    need(a.through%2 and a.through<=35 and all(len(q)%2==0 and a.through-len(q)>=11 for q in seeds),'invalid depth')
    need(min(a.jobs,a.verify,a.limit,a.memory_mib)>0,'invalid resources')
    prior=costs(a.prev)
    ordered=sorted(seeds,key=lambda q:-prior.get(encode(q),0))
    todo=[];jobs={};n=0;t0=time.monotonic()
    flags=dict(TAIL=a.tail,CACHE=4,CBITS=a.bits,FOLD=a.fold,PERSIST=int(not a.isolated),
               NEAR=a.near,SLICE=a.slice,SLICE_K=a.slice_k)
    if a.bank:flags['BANK']=str(a.bank)
    if a.advice:flags['ADVICE']=str(a.advice)
    a.out.mkdir(exist_ok=True,parents=True)
    info=dict(through=a.through,positions=len(seeds),splits=a.split,jobs=a.jobs,verify=a.verify,
        flags=flags,limit_per_piece=a.limit,exe=digest(Path(a.exe).read_bytes()),
        memory_mib_per_split=a.memory_mib,replay=digest(Path(a.checker).read_bytes()),input_sha=digest(a.input.read_bytes()),
        ordering=digest(a.prev.read_bytes())if a.prev else None)
    def schedule(prio,task):
        nonlocal n
        n+=1;heapq.heappush(todo,(prio,n,task))
    for i,q in enumerate(ordered):
        jobs[i]=Assembly(q,a.through,a.memory_mib*1024**2)
        schedule((0 if i<a.split else 2,i,0),(i,-2 if i<a.split else -1,q))
    init=Lock();tls=local()
    with ExitStack()as pool:
        detail=pool.enter_context((a.out/'jobs.jsonl').open('x'))
        report=pool.enter_context((a.out/'roots.jsonl').open('x'))
        atomic(a.out/'settings.json',(json.dumps(info,indent=1)+'\n').encode())
        def construct(task):
            i,b,q=task
            name='planner'if b==-2 else 'worker'
            if not hasattr(tls,name):
                cfg={**flags,'PLAN_ROOT':int(b==-2)}
                if b==-2:cfg['CBITS']=min(a.bits,13)
                with init:
                    proc=pool.enter_context(Worker(a.through,a.limit,10,a.exe,cfg))
                    setattr(tls,name,proc)
            return i,b,*getattr(tls,name).search(q)
        def audit(root):
            if not hasattr(tls,'replay'):
                with init:tls.replay=pool.enter_context(Replay(a.checker,a.cross))
            return root.finalize(tls.replay,None if a.discard else a.out/'proofs')
        with ThreadPoolExecutor(max_workers=a.jobs)as search,ThreadPoolExecutor(max_workers=a.verify)as verify:
            active=set();checking=set();results=[]
            last=0;plan_done=0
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
                    detail.write(json.dumps(dict(r,elapsed=round(last,6),parent=i,branch=b))+'\n')
                    if d is None:root.failure(b,r)
                    elif b==-2:
                        need(r['result']=='SPLIT','expected a partial plan')
                        for p in root.init(d):
                            # Far-away moves often share the guide. Start at
                            # intersections with short distances to existing stones.
                            distance=min(max(abs(p%15-x%15),abs(p//15-x//15))for x in root.q)
                            schedule((1,distance,i),(i,p,root.q+(p,)))
                        plan_done+=1
                    elif b==-1:root.direct=d
                    else:root.append(b,d)
                    if root.ready():
                        del jobs[i];checking.add(verify.submit(audit,root))
    need(not jobs and len(results)==len(seeds),'incomplete accounting')
    total=dict(info,seconds=round(time.monotonic()-t0,6),last_search=round(last,6),pieces=n,
        planned=plan_done,status=Counter(r['result']for r in results),retained=not a.discard)
    for key in ('visits','cpu','replay_seconds','hits','symmetry','bank','reuse_bytes','deferred','alternate',
                'near','one','fork','pair','body_bytes','verified_nodes','fouls','grouped','white','explicit'):
        total[key]=round(sum(r.get(key,0)for r in results),6)
    atomic(a.out/'summary.json',(json.dumps(total,indent=1)+'\n').encode())
    print(json.dumps(total),flush=True)
    return 0 if total['status']['SAFE']==len(seeds)else 1

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('through',type=int)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--verify',type=int,default=2)
    p.add_argument('--split',type=int,required=True)
    p.add_argument('--limit',type=int,default=8000000)
    p.add_argument('--memory-mib',type=int,default=4,help='spill threshold for each set of pieces')
    p.add_argument('--bits',type=int,default=15)
    p.add_argument('--tail',type=int,default=63)
    p.add_argument('--fold',type=int,default=5)
    p.add_argument('--prev',type=Path)
    p.add_argument('--bank',type=Path)
    p.add_argument('--advice',type=Path)
    p.add_argument('--near',type=int,default=0)
    p.add_argument('--slice',type=int,default=0)
    p.add_argument('--slice-k',type=int,default=7)
    p.add_argument('--isolated',action='store_true')
    p.add_argument('--exe',default='build/hold')
    p.add_argument('--checker',default='build/replay')
    p.add_argument('--cross',action='store_true')
    p.add_argument('--discard',action='store_true',help='timing only, discard after composite verification')
    sys.exit(run(p.parse_args()))
