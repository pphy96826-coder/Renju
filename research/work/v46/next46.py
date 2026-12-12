"""Single bounded continuation on the last orderly v45 checkpoint. No automatic loop."""
from f9 import *
from shape45 import *
import relay44,control,shape45
END=OUT/'end-9';R10=OUT/'r10'
from replay43 import validate
def before():
    preflight();next43.test()
    require(live() and next43.can_resume(read(C.STATE),read(MAIN/'manifest.json'),9),'not at round 9')
    result=read(A/'r9'/'completed.json')
    require(result==read(Y/'round-9.json') and not result['after']['error'],'bad round 9')
    require(read(A/'index.json')['runtime']==runtime() and read(A/'index.json')['passed'],'index')
    require(read(A/'matched.json')['passed'] and read(A/'shape.json')['source']==sha(Path(shape45.__file__).read_bytes()).hex(),'geometry')
    for name in ('bench45','bench45-reverse'):
        r=read(A/(name+'.json'))
        require(not r['onlyOLD'] and not r['onlyNEW'] and r['results']['v45']['solved']==21,'case difference')
    require(read(D/'relay-test.json')['signature']==relay44.sig(),'relay change')
def fingerprint():
    source=[Path(xt.__file__) for xt in [shape45,relay44,core]]+[Path(__file__)]
    source+=[A/'ladder.json',OUT/'src/f9.py']
    source+=[A/'r9'/('gaps-'+tag+'.json') for tag in ROOTS]+[END/'checkpoint'/'hashes.json']
    return sha(js(runtime()).encode()+b''.join(sha(p.read_bytes()) for p in source)).hex()
def inputs(h):
    archive=read(A/'r9'/('gaps-'+h+'.json'))
    rows=[row for row in archive['rows'] if len(row['path'].split())<31]
    history=read(END/'checkpoint'/'width-v21'/(h+'-progress.json'))
    frozen=history['ranks'];deck={}
    # For each candidate, count ancestors where this path was the only missing defense.
    gaps={moves(t['path']+' '+t['missing']) for t in rows}
    recent={board(moves(x['path'])) for x in archive['jobs'] if not x['verified']}
    def cost(v):
        q=moves(v['path']+' '+v['missing']);level=1
        while len(q)-2*level>=4 and q[:-2*level] in gaps:level+=1
        return len(q)-5*min(6,level-1),len(q),q
    for row in sorted(rows,key=cost):
        a=moves(row['path']);q=a+moves(row['missing'])
        if q[:2].hex()!=h or not V.valid(q) or len(q)%2:continue
        order=frozen.get(board(a).hex(),[])[:4]
        if len(order)!=4 or list(map(co,order))!=row['order']:continue
        if not all(q[i] in frozen.get(board(q[:i]).hex(),[])[:4] for i in range(3,len(q),2)):continue
        if board(q) in recent or any(board(y)==board(q) for y in deck):continue
        deck[q]=(-13000+cost(row)[0],dict(prefix=seq(a),order=row['order'],missing=[row['missing']]))
        if len(deck)>=28:break
    if h=='7060':
        a=moves('H8 G9 G7 I9 F7');order=frozen[board(a).hex()][:4]
        require(list(map(co,order))==['F9','I8','E7','H7'],'white six')
        for i,w in enumerate([order[2],order[3],order[1]]):
            deck[a+bytes([w])]=(-12986+i,dict(prefix=seq(a),order=list(map(co,order)),missing=[co(w)]))
    return deck
def engine():
    activate()
    live43.Graph=IndexedGraph
    parent=relay44.configure()
    class Opt(parent):
        def __init__(self,*args,**kw):
            super().__init__(*args,**kw)
            require(isinstance(self.graph,IndexedGraph),'missing index')
            self.priority44=inputs(self.tag)
            # Keep old tasks on disk. Reserve more time for the main solver
            # where the previous small proof-number runs had no completions.
            recent=read(A/'r9'/('gaps-'+self.tag+'.json'))['jobs']
            self.cooldown={board(moves(x['path'])) for x in recent if not x['verified']}
            if not any(x['verified'] for x in recent):self.dfpn_secs=92
            self.priority44={q:z for q,z in self.priority44.items() if board(q) not in self.cooldown}
        def warm7(self):
            if self.tag=='7060':
                item=read(A/'ladder.json')['proofs'][-1];q=moves(item['path'])
                require(seq(q)=='H8 G9 G7 I9 F7 F9','wrong target')
                g=self.shallow[board(q).hex()]
                n=verify(self.cache44,q,g,4,self.frozen,self.h,35)
                require(n==7490 and validate(g,required(V,g),self.graph.id,35).hex()==item['digest'],'F9 replay')
                self.memo[board(q)]=V.from_json(g)
                self.hydrated7[seq(q)]=n
            super().warm7()
            self.skip7.update(self.cooldown)
            # Try attaching newly resolved tasks to previously incomplete parent nodes.
            self.prejoined=[]
            for q,(_,row) in sorted(self.priority44.items(),key=lambda i:i[1][0]):
                if len(self.prejoined)>=5 or not live():break
                if not self.already(q):continue
                self.skip7.add(board(q))
                v=q
                while len(v)>=4 and len(self.prejoined)<5:
                    order=self.frozen.get(board(v[:-1]).hex(),[])[:4]
                    if len(order)!=4 or v[-1] not in order:break
                    joined=self.join44(v,dict(order=list(map(co,order))))
                    if not joined:break
                    self.prejoined.append(joined);v=v[:-2]
            V.report(dict(event='v46-ready',prejoined=self.prejoined,root=seq(self.p),indexed=True,shape=True,retained=len(self.priority44),skipped_last=len(self.cooldown),seconds=self.dfpn_secs))
        def store44(self):
            if self.test44:return
            items=[]
            for a,order in self.gaps44.values():
                if board(a[:-1]) in self.memo or self.frozen.get(board(a).hex(),[])[:4]!=order:continue
                miss=[w for w in order if board(a+bytes([w])) not in self.memo]
                if len(miss)==1:items.append(dict(path=seq(a),missing=co(miss[0]),order=list(map(co,order))))
            atomic(R10/('gaps-'+self.tag+'.json'),dict(stats=dict(self.gstats),rows=items,jobs=self.events7,prejoined=self.prejoined))
    return Opt
def save9():
    with (V.L.W/'supervisor.lock').open('a+') as supervisor,(V.L.W/'run.lock').open('a+') as driver:
        for lock in (supervisor,driver):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        before();END.mkdir(exist_ok=True)
        dest=END/'checkpoint'
        if not dest.exists():snapshot(dest)
        for k,dig in read(dest/'hashes.json').items():
            require(sha((dest/k).read_bytes()).hex()==dig,'hashes')
        import status9
        z=status9.status()
        require(not z['errors'] and z['active']==0 and z['round']==9,'driver')
        atomic(END/'audit.json',z)
        source=IndexedGraph()
        try:
            if not (END/'graph.sqlite3').exists():
                db=sqlite3.connect(END/'backup.tmp')
                try:
                    source.db.backup(db);db.execute('PRAGMA journal_mode=DELETE')
                    require(db.execute('pragma integrity_check').fetchone()==('ok',),'snapshot')
                finally:db.close()
                (END/'backup.tmp').replace(END/'graph.sqlite3')
        finally:source.close()
        print('CHECKPOINT',len(read(dest/'hashes.json')),flush=True)
def trial(h):
    with tempfile.TemporaryDirectory(dir=tdroot) as td:
        folder=Path(td);old=control.install_copy(folder,h)
        s=worker(bytes.fromhex(h),4,130,350)
        s.trace=folder/'trace.json';s.test44=True;s.flush_enabled=False;s.dfpn_secs=7;s.max44=5;s.jobs44=1
        s.graph.close();s.graph=IndexedGraph(4,35,dbcopy)
        try:
            s.before()
            require(s.cache44.raw is s.r,'leaked cache')
            s.dead=time.monotonic()+4
            ans=s.phase_search(s.p,17)
            if ans:verify(s.r,s.p,V.plan_json(s.p,ans),4,s.frozen,s.h,35)
            s.save(force=True)
            require(not any(board(moves(x['path'])) in s.cooldown for x in s.events7),'repeated shallow job')
            after=read(s.snap)
            require(all(after['ranks'].get(k,[])[:len(v)]==v for k,v in old['ranks'].items()),'changed rank')
            require(s.snap.parent==V.RUN and s.cache.parent==N.STATE and s.trace.parent==folder,'private paths')
            if h=='7052':
                k=board(moves('H8 H10 G7 I9 H6 J8')).hex()
                require(len(after['shallow'][k]['nodes'])==7394,'missing J8')
            return h,dict(visited=s.visits,retained=True,priority=len(s.priority44),prejoined=s.prejoined,dropped=len(s.skip7),events=s.events7,hydrated=s.hydrated7)
        finally:s.exports.clear();s.done()
def smoke():
    global worker,tdroot,dbcopy
    save9()
    import shutil
    worker=engine();control.CHECKPOINT=END/'checkpoint'
    with tempfile.TemporaryDirectory(dir=A) as td:
        tdroot=Path(td);dbcopy=tdroot/'trial.db'
        shutil.copyfile(END/'graph.sqlite3',dbcopy)
        with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:rows=dict(pool.map(trial,ROOTS,chunksize=1))
    obj=dict(parts=rows,signature=fingerprint(),ok=len(rows)==4 and all(t['retained'] for t in rows.values()))
    atomic(OUT/'smoke10.json',obj);print('SMOKE',obj['ok'])
if __name__=='__main__':
    if '--smoke' in sys.argv:smoke()
    elif '--run' in sys.argv:
        before();sm=read(OUT/'smoke10.json');require(sm['ok'] and sm['signature']==fingerprint(),'test stale')
        for h in ROOTS:
            k=h+'-progress.json'
            require((END/'checkpoint'/'width-v21'/k).read_bytes()==(MAIN/k).read_bytes(),'moved')
        R10.mkdir(exist_ok=False)
        next43.configure=engine;next43.run(9)
        atomic(R10/'completed.json',read(Y/'round-10.json'))
    else:before();print('ready')



