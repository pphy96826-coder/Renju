"""SQLite priority leases for independent White obligations, fully isolated from v21 live writes."""
from planner import *
import multiprocessing as mp,fcntl,uuid,shutil
MAIN=V.RUN
def mixed_targets():
    rows=[]
    for h in ROOTS:
        z=read(MAIN/(h+'-progress.json'))
        p=moves(z['hole'] or seq(bytes.fromhex(h)))
        if len(p)>6:
            for i in (len(p),min(26,len(p)),min(16,len(p)),min(10,len(p))):
                rows.append((p[:i],30+abs(len(p)-i)))
        for src in ('split','focus'):
            d=read(X/(src+'-'+h+'.json'))
            a=moves(d['prefix'])
            for row in d['targets']:
                if row['verified']:continue
                q=a+moves(row['reply'])
                rows.append((q,4 if src=='split' else 7))
                if row.get('hole'):
                    bad=moves(row['hole'])
                    for n in (30,24,18):
                        if n>len(q) and len(bad)>=n:rows.append((bad[:n],12+n/10))
        f=X/('relay-'+h+'.json')
        if f.exists():
            for lev in read(f)['levels'].values():
                for w,z in lev.get('replies',{}).items():
                    if not z['checks']:rows.append((moves(lev['prefix']+' '+w),2))
    return rows
def reachable(p,r,pins):
    if not V.valid(p) or len(p)%2 or p[:2].hex() not in ROOTS:return False
    for i in range(2,len(p),2):
        if pins.get(board(p[:i])) and p[i]!=pins[board(p[:i])][0]:return False
        if not check_action(r,p[:i],p[i]):return False
    return True
def seed(cap,limit=100):
    db=Graph(4,cap);r=Referee();items={}
    try:
        for p,prio in mixed_targets():
            if len(p)>=cap or (cap!=35 and len(p)<24):continue
            if db.options(p) or not reachable(p,r,db.pins):continue
            items[p]=min(prio,items.get(p,1000))
        with db.transaction() as conn:
            conn.executemany("INSERT OR IGNORE INTO task VALUES(?,?,?,'ready','',0,0,NULL,'')",
                [(db.id,p,prio) for p,prio in sorted(items.items(),key=lambda z:z[1])[:limit]])
        print('QUEUE',cap,db.summary(),flush=True)
    finally:r.close();db.close()
def claim(db,owner,ttl,root=None):
    with db.transaction() as conn:
        now=time.time()
        conn.execute("UPDATE task SET status='ready',owner='' WHERE profile=? AND status='leased' AND expiry<?",(db.id,now))
        sql="SELECT path FROM task WHERE profile=? AND status='ready' "
        args=[db.id]
        if root is not None:sql+=' AND substr(path,1,2)=? ';args.append(bytes.fromhex(root))
        row=conn.execute(sql+' ORDER BY priority,attempts,path LIMIT 1',args).fetchone()
        if not row:return
        conn.execute("UPDATE task SET status='leased',owner=?,expiry=?,attempts=attempts+1 WHERE profile=? AND path=?",
                     (owner,now+ttl,db.id,row[0]))
        return row[0]
def finish_task(db,owner,p,receipt,metrics):
    with db.transaction() as conn:
        update=conn.execute("""UPDATE task SET status=?,result=?,last=?,expiry=0
           WHERE profile=? AND path=? AND owner=? AND status='leased'""",
           ('verified' if receipt else 'open',receipt,js(metrics),db.id,p,owner))
        require(update.rowcount==1,'expired lease')

@contextlib.contextmanager
def sandbox(root,cap,seconds=120,width=4):
    oldrun=V.RUN;oldstate=N.STATE;native=N.Native
    idx=transfer.load_index(V)
    base=finish.adapt(V,transfer.make_search(V,V.Search,idx,use_seeds=(cap==35 and width==4)))
    with tempfile.TemporaryDirectory(dir=Y) as td:
        path=Path(td);V.RUN=N.STATE=path;N.Native=RecoveryNative
        z=read(MAIN/(root.hex()+'-progress.json'))
        for flag in MAIN.glob('*.enabled'):shutil.copyfile(flag,path/flag.name)
        oldenv=os.environ.get('RAPFI_PROOF_TAPE')
        try:
            s=base(root,width,seconds,2000)
            try:
                s.trace=path/'trace.json';s.snap=path/'scratch.json';s.max_ply=cap
                s.enabled=cap==35 and width==4
                s.engine.e.game_ply_cap=cap;s.native_white.game_ply_cap=cap
                s.frozen=V.spine_normalize(z['ranks'],s.spine)
                s.prev=z.get('choices',{});s.paths=z.get('paths',{})
                s.cautious=False
                yield s
            finally:s.done()
        finally:
            V.RUN=oldrun;N.STATE=oldstate;N.Native=native
            if oldenv is None:os.environ.pop('RAPFI_PROOF_TAPE',None)
            else:os.environ['RAPFI_PROOF_TAPE']=oldenv

def worker(args):
    cap,budget,per,root=args
    ident=uuid.uuid4().hex;end=time.monotonic()+budget;db=Graph(4,cap)
    try:
        while time.monotonic()+1<end and room():
            p=claim(db,ident,max(120,per*3),root)
            if not p:break
            start=time.monotonic()
            with sandbox(p[:2],cap,per+10) as s:
                solver=Planner(s,db,min(per,max(.1,end-time.monotonic())),400,4)
                z=solver.run(p)
                res=bytes.fromhex(solver.receipt) if z else None
                if z:
                    verify(s.r,p,db.unpack(res,p),4,s.frozen,s.h,cap)
                metrics=dict(path=seq(p),cap=cap,seconds=round(time.monotonic()-start,3),verified=bool(z),
                             black=s.calls,white=s.white_queries,**solver.stats)
                finish_task(db,ident,p,res,metrics)
                print('DFPN',js(metrics),flush=True)
    finally:db.close()
if __name__=='__main__':
    cap,total,per=map(int,sys.argv[1:4])
    with (Y/('jobs-'+str(cap)+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        seed(cap)
        count=4 if cap==35 else 2
        with mp.get_context('fork').Pool(count) as pool:
            pool.map(worker,[(cap,total,per,None) for _ in range(count)])
        print('COMPLETE',cap,flush=True)
