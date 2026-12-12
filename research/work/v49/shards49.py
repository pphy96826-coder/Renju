"""Resumable width-eight delta extraction, immutable chunks and exclusive writer."""
from expand49 import *
CHUNKS=J8/'chunks'
def key(row):
    p=bytes.fromhex(row['p'])
    return p[:2].hex(),board(p+bytes([row['b']]))
def put(t,row):
    require(t['p'].hex()==row['p'] and t['b']==row['b'] and t['tail']==row['tail'],'wrong task')
    ws=row['ord']
    require((len(ws)==len(set(ws))==8 and ws[:len(t['old'][:8])]==t['old'][:8]) or not ws,'old prefix')
    require(set(row['leaves'])<=set(map(str,ws[4:])),'leaf outside new replies')
def run_chunk(pair):
    name,work=pair
    f=CHUNKS/(name+'.json')
    if f.exists():return name,len(work)
    if not live8():return name,0
    rows=run_batch(work)
    if len(rows)==len(work):
        for t,row in zip(work,rows):put(t,row)
        atomic(f,dict(name=name,profile=id8,rows=rows))
        return name,len(rows)
    return name,0
def chunks(tasks,n=64):
    pilot=read(J8/'pilot.json');done={}
    require(pilot['profile']==ident8(),'pilot profile')
    for row in pilot['rows']:
        k=key(row);put(tasks[k],row)
        require(k not in done,'duplicate pilot');done[k]=row
    todo=sorted((t for k,t in tasks.items() if k not in done),key=lambda t:(len(t['p']),t['p'],t['b']))
    jobs=[]
    for i in range(0,len(todo),n):
        batch=todo[i:i+n];data=js([[t['p'].hex(),t['b'],t['old'],t['ls']] for t in batch])
        jobs.append((sha(data.encode()).hex(),batch))
    return jobs,done
def gather(tasks):
    jobs,done=chunks(tasks)
    for name,batch in jobs:
        path=CHUNKS/(name+'.json')
        if not path.exists():continue
        d=read(path);require(d['profile']==ident8() and d['name']==name and len(d['rows'])==len(batch),'chunk')
        for t,row in zip(batch,d['rows']):
            put(t,row);k=key(row);require(k not in done,'double commit');done[k]=row
    require(set(done)<=set(tasks),'extraneous');return done
def expand(workers):
    global id8
    m,idx=guard8();id8=ident8();require(read(J8/'scope.json')['id']==id8,'profile')
    CHUNKS.mkdir(exist_ok=True)
    with (J8/'chunks.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        tasks,*_=feed(m)
        jobs,pilot=chunks(tasks);t0=time.monotonic();processed=len(pilot)
        print('START',len(tasks),len(pilot),len(jobs),workers,flush=True)
        with mp.get_context('fork').Pool(workers,maxtasksperchild=18) as pool:
            for i,(name,n) in enumerate(pool.imap_unordered(run_chunk,jobs,chunksize=1)):
                processed+=n
                if i%10==0 or i+1==len(jobs):
                    print('COMMITTED',i+1,processed,len(tasks),round(time.monotonic()-t0,2),flush=True)
                if not live8():break
        done=gather(tasks);c=counts(done.values())
        atomic(J8/'extraction.json',dict(profile=id8,expected=len(tasks),stats=c,complete=len(done)==len(tasks),seconds=time.monotonic()-t0,workers=workers))
        print('STAGED',c,flush=True)
if __name__=='__main__':expand(16)
