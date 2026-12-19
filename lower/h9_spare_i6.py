"""Finite H8 H9 K8 I8 J7 side search. Linux only. Positive proofs only.
Run at lower priority than the main search. Residual CPU is measured, not assumed.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,os,time,json,shutil,gzip,threading,zlib,sys
from pathlib import Path as P
from collections import Counter,defaultdict
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from defense import Replay,Worker,accept,cell,digest,encode,parsed,atomic,need
from pool_stream import read_seed
from bank import canonical
from h9_catalog import Catalog,position
from h9_resources import safe_jobs
from h9_bridge import valid
from forest import Forest
from queue33 import rows
G=1<<30
ROOT=parsed('H8 H9 K8 I8 J7')
D=P('cut33/build/short33')
PREFIX=['I6 I9','I6 I7']
TARGET=[ROOT+parsed(s)for s in PREFIX]
def save(path,obj):atomic(path,(json.dumps(obj,separators=(',',':'))+'\n').encode())
def cpu():
    cores=os.sched_getaffinity(0)
    total=idle=0
    for line in P('/proc/stat').read_text().splitlines():
        key,*a=line.split()
        if key.startswith('cpu') and key[3:].isdigit()and int(key[3:])in cores:
            t=list(map(int,a[:8]));total+=sum(t);idle+=t[3]
    return total,idle,len(cores)
def available():
    return int(P('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])<<10
def resize(prev,running,idle,guard,maximum,headroom):
    if not headroom:return 0
    want=max(1,int(running+idle-guard))
    # Rapid reduction when the main pool wakes up, slow ramp after a lull.
    return min(maximum,headroom,prev+max(2,maximum//4),want)
def owner(k):
    # Exact equality uses the complete colored board, never its shard number.
    return 'win' if zlib.crc32(k)%7==0 else 'cloud'
def occupied():
    busy=set();now=time.time()
    for pat in ('m*h9*','mainH9*'):
        for p in P('.').glob(pat):
            if not p.is_dir()or(p/'summary.json').exists():continue
            f=D/(p.name+'.txt')
            if not f.is_file():f=P(p.name+'.txt')
            if f.is_file() and now-f.stat().st_mtime<3600:
                for s in f.read_text().splitlines():
                    if not s.strip():continue
                    h=parsed(s);q=h if len(h)%2 else h[:-1]
                    if 5<=len(q)<=27:busy.add(position(q))
    return busy
class QueueForest(Forest):
    k=staticmethod(position)
    def cost(self,q):
        c=self.costs.get(self.k(q),())
        return super().cost(q)+130*int(sum(v[0]=='UNKNOWN'for v in c)>=2)
def select(index,host,issued,budget):
    def done(pattern):return sorted(p.parent for p in P('.').glob(pattern+'/summary.json'))
    g=QueueForest(33)
    folders=done('m[0-9]*h9*')
    history=done('mainH9*')+done('main[0-9]*c*')+done('h9campaign/join*')+done('pressure*/join*')
    index.snapshot(g,folders,history,TARGET+[ROOT])
    if not g.choose(ROOT).price or all(not g.choose(q).price for q in TARGET):return [],'ready'
    # These labels are only queue hints. The main solver validates all exclusions.
    avoid={canonical(parsed(p.read_text().strip()),0)for p in P('build/h9-refuted').glob('*/target.txt')}
    blocked=occupied()|issued;pending={};visited={};tracked=Counter()
    def explore(q,rank,group,dist=0):
        k=g.k(q)
        if visited.get(k,999999)<=rank:return
        visited[k]=rank
        v=g.choose(q)
        if not v.price or len(q)>23:return
        if len(q)>=9 and k not in blocked and owner(k)==host:
            runs=g.costs.get(k,())
            misses=sum(r[0]=='UNKNOWN'for r in runs)
            # Keep each host on disjoint, moderately sized unresolved positions.
            # A repeated limit gets extra work only if this pass raises its budget.
            used=max((r[1]for r in runs),default=0)
            if misses<2 and len(runs)<6 and used<budget*0.82 and valid(q):
                if v.kind=='split' or (len(q)>=11 and len(v.leaves)>=4 and misses==0):
                    score=rank+min(4,len(runs))*5+misses*13+int(v.kind!='split')*7
                    score+=min(4,max(0,15-len(q)))
                    value=(score,len(runs),-len(q),q,group,tuple(r[2]for r in runs))
                    if k not in pending or value[:4]<pending[k][:4]:pending[k]=value
        if len(q)>=23:return
        for h,f,children in g.plans.get(k,()):
            if not children or canonical(h,0)in avoid:continue
            main=v.kind=='join'and f==v.source[1]
            focus=len(h)==8 and cell(h[-1]) in ('K7','J6','H7')
            off=int(not(main or focus))
            if dist+off>2:continue
            left=[x for x in children if g.choose(x).price]
            if not left:continue
            if not main and not focus and len(h)<=8 and len(left)>60:continue
            preference=0 if len(h)!=8 or cell(h[-1]) in ('K7','H7') else 4
            cost=preference+rank+off*11+int(not main and focus)*2+(0 if len(left)<=2 else 2 if len(left)<=14 else 5)
            for x in left:explore(x,cost,group,dist+off)
    for i,q in enumerate(TARGET):
        if g.choose(q).price:explore(q,(0,1,2,10)[i],PREFIX[i])
    for val in pending.values():tracked[val[4]]+=1
    return sorted(pending.values(),key=lambda v:v[:4]),dict(tracked)
def run(a):
    win=a.host=='win'
    name='mainH9Spare'+a.label
    stop=P(name+'.stop')
    exe='build/mirror_paired' if win else 'build/mirror'
    reserve=(113 if win else 61)*G
    volume=os.environ.get('H9_HOST_VOLUME', '.')
    guard=2 if win else 6
    need(a.label.isalnum() and 0<a.jobs<=(10 if win else 56)and 500000<=a.cap<=120000000,'invalid arguments')
    index=Catalog();issued=set();began=time.monotonic();until=began+a.seconds
    def enough():
        if stop.exists()or time.monotonic()>=until:return False
        if shutil.disk_usage(volume).free<reserve+4*G:return False
        if win and (P('h9campaign/confirmed.jsonl').exists()and any(
             r['head'].startswith(encode(ROOT))and r['result']=='SAFE' and r.get('through')==33
             for r in rows(P('h9campaign/confirmed.jsonl')))):return False
        return True
    flags=dict(POLICY=9,CACHE=4,CBITS=17,PERSIST=1,TAIL=63,FOLD=5,SLICE=a.cap//11,SLICE_K=7,SPILL_EDGES=1,EDGE_DEPTH=4)
    if a.hints:need(a.hints.is_file(),'missing hints');flags['ADVICE']=str(a.hints)
    # A checker never accepts a result based on a ranking, an old limit or a journal.
    args=dict(through=33,cap=a.cap,width=a.width,max_jobs=a.jobs,exe=digest(P(exe).read_bytes()),replay=digest(P('build/replay').read_bytes()))
    tls=threading.local();guard_lock=threading.Lock();nums=Counter()
    with ExitStack()as ctx:
        def one(q,paths):
            if not hasattr(tls,'w'):
                with guard_lock:tls.w=ctx.enter_context(Worker(33,a.cap,a.width,exe,flags))
            token=digest(bytes([33])+bytes(q))+'.gz'
            seed=read_seed(paths,token)if paths else None
            r,body=tls.w.search(q,seed=seed)
            r['resumed_bytes']=len(seed or b'')
            if body is None:tls.w.journal()
            return q,r,body
        def check(q,r,body,out):
            if not hasattr(tls,'v'):
                with guard_lock:tls.v=ctx.enter_context(Replay())
            need(r['result']=='CANDIDATE','unexpected output')
            return accept(r,body,tls.v,q,out/'proofs')
        cap=min(a.jobs,4 if win else 16)
        sample=cpu();tick=time.monotonic()
        with ThreadPoolExecutor(a.jobs)as cpu_pool,ThreadPoolExecutor(1 if win else 3)as tests:
            for batch in range(1,a.batches+1):
                if not enough():break
                start=time.monotonic()
                items,info=select(index,a.host,issued,a.cap)
                print('queue',batch,len(items),info,'index',round(time.monotonic()-start,2),flush=True)
                if a.dry:
                    for r in items[:6]:print(r[0],encode(r[3]))
                    break
                if not items:break
                batch_start=time.time();out=P(name+('%04d'%batch));out.mkdir()
                settings=dict(args,started=batch_start,initial_cap=cap)
                save(out/'settings.json',settings)
                batch_limit=max(6,min(2*a.jobs,len(items)))
                active=set();checks=set();counts=Counter();heads=[];i=0;end=False;peak=0
                def put(r):
                    r.update(elapsed=round(time.time()-batch_start,4),returned=time.time())
                    counts[r['result']]+=1;counts['visits']+=r['visits'];counts['verified']+=r.get('verified_nodes',0)
                    counts['resumed']+=int(r.get('resumed_bytes',0)>0)
                    fp.write(json.dumps(r,separators=(',',':'))+'\n')
                with (out/'trials.jsonl').open('x',buffering=1) as fp:
                    busy=occupied()
                    while active or checks or not end:
                        now=time.monotonic()
                        if now-tick>=1.5 or not heads:
                            new=cpu();idle=(new[1]-sample[1])*new[2]/max(1,new[0]-sample[0]);sample=new;tick=now
                            headroom=safe_jobs(a.jobs,reserve)[0]
                            if win:headroom=min(headroom,max(0,(available()-8*G)//(700<<20)))
                            cap=resize(cap,len(active),idle,guard,a.jobs,headroom)
                            if cap==0 or not enough():end=True
                        while not end and len(active)<cap and len(checks)<6:
                            if i>=len(items)or len(heads)>=batch_limit:
                                end=True;break
                            row=items[i];i+=1;q=row[3];k=position(q)
                            if k in issued or k in busy:continue
                            issued.add(k);heads.append(encode(q))
                            active.add(cpu_pool.submit(one,q,row[5]));peak=max(peak,len(active))
                        if not active and not checks:break
                        for future in wait(active|checks,timeout=1,return_when=FIRST_COMPLETED).done:
                            if future in checks:
                                checks.remove(future);put(future.result())
                            else:
                                active.remove(future);q,r,body=future.result()
                                if body is None:put(r)
                                else:checks.add(tests.submit(check,q,r,body,out))
                    fp.flush();os.fsync(fp.fileno())
                need(sum(1 for _ in rows(out/'trials.jsonl'))==len(heads),'trial count')
                cfg=dict(settings,positions=len(heads),jobs=peak,wall=round(time.time()-batch_start,4),counts=counts)
                atomic(out/'searched.txt',(''.join(h+'\n'for h in heads)).encode())
                save(out/'summary.json',cfg);nums.update(counts)
                print(out,len(heads),'peak',peak,'seconds',cfg['wall'],dict(counts),flush=True)
                if cap==0:break
    print('finished',len(issued),round(time.monotonic()-began,1),dict(nums),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('host',choices=['win','cloud']);p.add_argument('label')
    p.add_argument('--jobs',type=int,required=True);p.add_argument('--seconds',type=int,required=True)
    p.add_argument('--cap',type=int,default=61000000);p.add_argument('--width',type=int,default=54)
    p.add_argument('--batches',type=int,default=120);p.add_argument('--hints',type=P);p.add_argument('--dry',action='store_true')
    run(p.parse_args())
