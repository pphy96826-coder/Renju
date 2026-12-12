"""One persistent, work-conserving pool for three kinds of Renju search.
Keep already running residents. New workers can execute a fixed Black action too.
Pending spare work may overlap the next planning pass. Only signed graphs count.
"""
from drive74 import *
from collections import deque
from multiprocessing.connection import wait
import rapid74,resident74 as R,hunt74,issue74,split74,splitworker74
import traceback,resource
CAP=len(os.sched_getaffinity(0))
_runtime=globals().setdefault("_runtime",{})
ext=_runtime.setdefault("ext",set())
batchplan=_runtime.setdefault("batchplan",{})
tail=_runtime.setdefault("tail",{})
spills=D74/'spares'
merged=_runtime.setdefault("merged",set())
warm=_runtime.setdefault("warm",set())

ahead=_runtime.setdefault('ahead',{})
partial=_runtime.setdefault('partial',{})
def subjob(task):
    if len(task)==2:return normal(task)
    folder,idx,spec=task
    h,b,sec,_=spec
    w=rapid74.worker
    saved=w.__class__
    try:
        w.__class__=splitworker74.OneMove
        d=splitworker74.run(spec)
    finally:w.__class__=saved
    g=folder/str(idx);g.mkdir(exist_ok=True)
    atomic(g/'jobs.json',[[h,sec]])
    z=g/(h+'.gz')
    tmp=z.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(js(d).encode(),compresslevel=3,mtime=0));tmp.replace(z)
    return h,[b,splitworker74.fingerprint(d),int(d['closed'])]

def launch(pipe):
    global normal
    os.nice(6)
    normal=rapid74.perjob;rapid74.perjob=subjob
    R.receive(pipe)

def add_one():
    a,b=mp.get_context('fork').Pipe()
    child=mp.get_context('fork').Process(target=launch,args=(b,),daemon=True)
    child.start();b.close()
    R.pool[a]=child;ext.add(a)
    return a

def grow():
    before=len(R.pool)
    if before>=CAP:return
    soft,hard=resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft<4*CAP+256:resource.setrlimit(resource.RLIMIT_NOFILE,(min(4*CAP+256,hard),hard))
    if before==0:R.base=len(repair8.forest.trees)
    while len(R.pool)<CAP:add_one()
    print('POOL_READY',len(R.pool),'preserved',before,'new',len(R.pool)-before,flush=True)

def task_key(x):
    return rt(x[0])

def prepare(f,book,i,groups,pins,jobs,cost,paused):
    # Each board belongs to the most consequential still-open ancestor.
    # Start one job in each group, then allocate by parent gain and estimated cost.
    roots=sorted(groups,key=lambda row:(len(row[1])%2,-row[3],row[0],-row[4]))
    # Pending probes have not yet been replayed. They can defer a duplicate
    # request, but can never discharge an original obligation.
    duplicate=set(jobs)&warm
    if len(duplicate)<len(jobs):
        for k in duplicate:del jobs[k]
    else:duplicate=set()
    print('INFLIGHT_SKIP',i,len(duplicate),flush=True)
    spares=[];owners={};buckets=[];taken=set(jobs);seen=set()
    for price,p,ts,n,age in roots:
        distinct=[];h=p.hex()
        for q in sorted(ts,key=cost):
            k=rt(q)
            if k in seen or k in f.trees:continue
            seen.add(k);owners[k]=h
            if k in taken or k in warm or k in paused:continue
            distinct.append(q)
        if distinct:
            weight=(1+min(3,n))*(1+min(15,age)/30.)*(.68 if len(p)%2 else 1.)
            buckets.append((weight,h,distinct))
    for weight,h,qs in buckets:
        for n,q in enumerate(qs):
            spares.append((n/weight,cost(q),q,h))
    extra=[]
    for _,__,q,h in sorted(spares):
        k=rt(q)
        if k in taken:continue
        taken.add(k)
        extra.append((q,7 if len(q)<22 else 4))
        if len(extra)>=3*CAP:break
    if len(extra)<3*CAP and jobs:
        import reserve74,failures74
        initial=len(extra)
        reserve74.fill(f,book,roots,pins,taken,warm,paused,extra,owners,3*CAP,failures74.totals)
        print('SIBLING_FILL',i,len(extra)-initial,flush=True)
    plan,who=[],{}
    if jobs and not (D74/'NO_SPLIT').exists() and not (split74.S/('run%03d'%i)).exists():
        plan,who=split74.propose(f,book,i,groups,pins,jobs)
    # Keep at least one slot per reachable main obligation when it has a live job.
    by={};order=[]
    for k,x in jobs.items():
        label=owners.get(k,x[0][:4].hex())
        by.setdefault(label,[]).append(x)
    for label,values in by.items():
        if label in who:order.append(values[0])
    front={rt(p) for p,s in order}
    order.extend(x for k,x in jobs.items() if k not in front)
    batchplan[i]=(plan,who,extra,owners)
    return order

def collect(f,book,counter):
    if not spills.is_dir():return
    for folder in sorted(spills.glob('run[0-9]*')):
        if folder in merged or not (folder/'assigned.json').exists():continue
        jobs=read(folder/'assigned.json');idx=int(folder.name[3:])
        source=D74/('wave%03d'%idx)
        ready=[[h,t] for h,t in jobs if (source/(h+'.gz')).is_file()]
        alive=len(ready)!=len(jobs) and any(x[0]==idx for x in tail.values())
        before_seen=partial.setdefault(idx,set())
        new=[[h,t] for h,t in ready if h not in before_seen]
        if not new and alive:continue
        # Results use the same atomic files as ordinary jobs. Keep a separate roster.
        for h,t in new:
            a=source/(h+'.gz');b=folder/a.name
            if not b.exists():os.link(a,b)
            require(a.samefile(b),'spare file changed')
        atomic(folder/'jobs.json',new)
        before=len(f.trees)
        if new:absorb74(f,book,counter,folder)
        for h,t in new:
            warm.discard(rt(bytes.fromhex(h)))
            before_seen.add(h)
        atomic(folder/'jobs.json',ready)
        if not alive:
            merged.add(folder);partial.pop(idx,None)
            for h,t in jobs:warm.discard(rt(bytes.fromhex(h)))
        print('SPARES_MERGED',idx,len(new),'total',len(ready),len(jobs),'trees',len(f.trees)-before,flush=True)

def batch(folder,jobs,n):
    idx=int(folder.name[4:])
    plan,who,extra,owners=batchplan.pop(idx,([],{},[],{}))
    folder.mkdir(exist_ok=True)
    spec=[[p.hex(),t]for p,t in jobs]
    if (folder/'jobs.json').exists():require(spec==read(folder/'jobs.json'),'altered replay')
    else:atomic(folder/'jobs.json',spec)
    require(len(set(rt(q) for q,s in jobs+extra))==len(jobs)+len(extra) and jobs,'duplicate work')
    (folder/'planner.txt').write_text((D74/'src/priority74.py').read_text())
    side=split74.S/('run%03d'%idx)
    if plan:
        require(len(plan)==len(set((rt(bytes.fromhex(h)),b)for h,b,*a in plan)),'duplicate action')
        side.mkdir(parents=True,exist_ok=True)
        atomic(side/'plan.json',plan);atomic(side/'owners.json',who)
    grow()
    start=time.monotonic()
    recent=R.news();R.used+=1
    data=folder/'delta.tmp'
    data.write_bytes(pickle.dumps((recent,hunt74.avoid,hunt74.attempts,hunt74.hints),protocol=5))
    print('LAUNCH',folder.name,len(R.pool),len(jobs),'service',R.used,'cache_new',len(recent),'split',len(plan),'spare',len(extra),'overlap',len(tail),flush=True)
    backlog=deque(jobs);options=deque(enumerate(plan));more=deque(extra)
    assigned=[];entries=[None]*len(plan)
    active={};quota=Counter();participation=Counter();own=Counter();failed=Counter()
    spare=spills/('run%03d'%idx)
    pending=len(jobs)+len(plan);done_side=0;wins=0
    spare.mkdir(parents=True,exist_ok=True)
    def send(c):
        if c in ext and options:
            j,z=options.popleft();task=(side,j,z);kind='split'
        elif backlog:task=backlog.popleft();kind='main'
        elif more and quota[c]<3:
            task=more.popleft();kind='extra';quota[c]+=1
            assigned.append([task[0].hex(),task[1]])
            warm.add(rt(task[0]))
        else:return
        active[c]=(kind,task)
        if kind!='split':own[owners.get(rt(task[0]),task[0][:4].hex())]+=1
        participation[R.pool[c].pid]+=1
        c.send(('job',task))
    def sync(c):
        c.send(('delta',(folder,data)))
        active[c]=('init',None)
    for c in list(R.pool):
        if c in tail:active[c]=('prev',tail[c][1])
        else:sync(c)
    while pending or any(k in ('prev','init')for k,t in active.values()):
        changed=wait(active,timeout=90)
        if not changed:raise TimeoutError('no worker reply in 90 seconds')
        for c in changed:
            kind,task=active.pop(c)
            try:
                status,z=c.recv()
                if status=='error':raise RuntimeError(z)
                if kind=='init':require(status=='ready','bad delta')
                else:
                    require(status=='ok' and z[0]==(task[2][0] if kind=='split' else task[0].hex()),'work reply mismatch')
            except (EOFError,OSError,RuntimeError) as exc:
                # Replace only an exited worker. Requeue unfinished mandatory work.
                print('POOL_REPAIR',R.pool[c].pid,kind,str(exc)[-600:],flush=True)
                proc=R.pool.pop(c);proc.join(1);ext.discard(c);c.close();tail.pop(c,None);ahead.pop(c,None)
                if kind=='main':backlog.appendleft(task)
                if kind=='split':options.appendleft((task[1],task[2]))
                failed[str(task)]+=1
                if failed[str(task)]>2:raise
                sync(add_one());continue
            if kind=='prev':
                if c in ahead:
                    tail[c]=ahead.pop(c)
                    active[c]=('prev',tail[c][1])
                else:del tail[c];sync(c)
                continue
            if kind=='split':
                _,j,(h,b,t,_) = task
                require(z[1][0]==b,'wrong split move')
                entries[j]=[h,b,z[1][1]];wins+=z[1][2];pending-=1;done_side+=1
                if done_side==len(plan):
                    dt=round(time.monotonic()-start,3)
                    atomic(side/'complete.json',dict(profile=ident8(),workers=len(ext),seconds=dt,entries=entries))
                    print('SPLIT_FINISHED',side.name,len(who),len(plan),dt,'won',wins,flush=True)
            elif kind=='main':
                pending-=1
                if z[1]:print('T',z[0],*z[1],flush=True)
            send(c)
    data.unlink(missing_ok=True)
    for c,(kind,x) in active.items():
        require(kind=='extra','pending mandatory task')
        tail[c]=(idx,x)
    # Leave bounded useful work in flight while the coordinator walks the DAG.
    # One successor per busy worker at most. Drain replies before its next delta.
    for c in sorted(R.pool,key=lambda x:(x in tail,quota[x])):
        if not more:break
        task=more.popleft()
        if c in tail:ahead[c]=(idx,task)
        else:tail[c]=(idx,task)
        c.send(('job',task))
        assigned.append([task[0].hex(),task[1]])
        warm.add(rt(task[0]))
        participation[R.pool[c].pid]+=1
        own[owners.get(rt(task[0]),task[0][:4].hex())]+=1
    atomic(spare/'assigned.json',assigned)
    counts=Counter()
    for d in rapid74.packrapid(folder):
        counts.update(d['counts']);counts['done']+=d['closed'];counts['records']+=len(d['records'])
    elapsed=round(time.monotonic()-start,3)
    atomic(folder/'capacity.json',dict(limit=CAP,processes=len(R.pool),tasks=participation,queued=len(ahead),overlap=len(tail),split=len(plan),spares=len(assigned),groups=own,targets=who))
    atomic(folder/'complete.json',dict(seconds=elapsed,counts=counts,resident=R.used))
    print('POOL_WORK',idx,len(participation),'of',len(R.pool),'main',len(jobs),'split',len(plan),'spares',len(assigned),'overlap',len(tail),'queued',len(ahead),flush=True)
    print('END',folder.name,elapsed,dict(counts),flush=True)
    issue74.pending()
