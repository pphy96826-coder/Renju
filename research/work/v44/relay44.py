"""One bounded, guarded continuation. Reuse compatible ancestors and join repeatedly after every solved task."""
from schedule44 import *
import control
R7=D/'r7'
inputs=['src/relay44.py','src/forced44.py','src/last44.py','src/drain44.py','src/push44.py',
        'parent-7052.json','sealed-6/seal.json','end-6/checkpoint/hashes.json']+[
        a+h+'.json' for h in ROOTS for a in ['push-','horizon-','forced-','frontier6/']]
def sig():
    return sha(signature().encode()+b''.join(sha((D/k).read_bytes()) for k in inputs)).hex()
def guard():
    preflight();next43.test()
    require(next43.can_resume(read(C.STATE),read(MAIN/'manifest.json'),6) and not C.stats()['error'],'not at 6')
    require(read(D/'sealed-6/seal.json')['sync'] and read(D/'smoke.json')['signature']==signature(),'test')
    for h in ROOTS:
        require(sha((MAIN/(h+'-progress.json')).read_bytes()).hex()==read(D/('frontier6/'+h+'.json'))['source'],'changed')
def deck(h):
    push=read(D/('push-'+h+'.json'));older={moves(t['target']) for t in push['work']}
    skip={moves(p) for p in push['covered']}
    pending={};seen=set()
    rows=read(D/('horizon-'+h+'.json'))['sites']
    for z in sorted(rows,key=lambda row:(len(row['prefix'].split()),row['prefix'])):
        q=moves(z['prefix']+' '+z['missing'][0])
        if q in skip or board(q) in seen:continue
        seen.add(board(q));pending[q]=(-3000+len(q)+(400 if q in older else 0),z)
    return pending
def choose(g,owner,h,ignored):
    now=time.time()
    with g.transaction() as db:
        db.execute("UPDATE task SET status='ready',expiry=0,owner='' WHERE profile=? AND status='leased' AND expiry<?",(g.id,now))
        rows=db.execute("""SELECT path FROM task WHERE profile=? AND status='ready' AND substr(path,1,2)=?
            ORDER BY priority,attempts,path""",(g.id,bytes.fromhex(h)))
        q=next((q for q, in rows if board(q) not in ignored and len(q)<32),None)
        if q is not None:
            rc=db.execute("""UPDATE task SET status='leased',owner=?,expiry=?,attempts=attempts+1
                WHERE profile=? AND status='ready' AND path=?""",(owner,now+330,g.id,q))
            require(rc.rowcount==1,'lease collision')
            return q
def configure():
    Parent=configure44()
    class Relay(Parent):
        def __init__(self,*args,**kw):
            super().__init__(*args,**kw)
            self.priority44=deck(self.tag);self.skip7=set();self.hydrated7={}
            self.dfpn_secs=145;self.jobs44=8;self.events7=[]
        def already(self,q):
            k=board(q)
            if k in self.memo:return True
            if not self.graph.options(q,1):return False
            t,_=self.graph.fetch(self.cache44,q,self.frozen,False,True)
            if not t:return False
            self.memo[k]=t
            return True
        def warm7(self):
            if self.tag=='7052':
                meta=read(D/'parent-7052.json');q=moves(meta['parent'])
                obj=self.graph.unpack(bytes.fromhex(meta['digest']),q)
                staged=dict(self.frozen)
                for k,v in required(V,obj).items():
                    w=staged.get(k,[])
                    require(w[:len(v)]==v[:len(w)],'J8 conflict')
                    if len(w)<len(v):staged[k]=v
                n=verify(self.r,q,obj,4,staged,self.h,35)
                require(n==meta['nodes'] and reachable(q,self.r,self.h),'J8 replay')
                self.frozen.update(staged);self.hold(q,V.from_json(obj))
                self.hydrated7[seq(q)]=n
            self.preload44()
            rows=self.graph.db.execute("SELECT path FROM task WHERE profile=? AND substr(path,1,2)=? AND status='ready'",
                                       (self.graph.id,self.p)).fetchall()
            for q in set([q for q, in rows]+list(self.priority44)):
                if len(q)<6:continue
                # Only skip the obsolete obligation in this scheduling pass.
                # Never write a descendant result based on an ancestor.
                if any(self.already(q[:i]) for i in range(4,len(q),2)):self.skip7.add(board(q))
            self.priority44={q:z for q,z in self.priority44.items() if board(q) not in self.skip7}
            V.report(dict(event='v44-relay',root=seq(self.p),hydrated=self.hydrated7,skip=len(self.skip7),fresh=len(self.priority44)))
        def before(self):
            self.warm7()
            if self.dfpn_secs<=0:return
            end=min(self.dead-2,time.monotonic()+self.dfpn_secs)
            owner=uuid.uuid4().hex;ignored=set(self.skip7)
            enqueue(self.graph,self.tag,self.r,self.priority44)
            for j in range(self.jobs44):
                if time.monotonic()+2>=end or not ok():break
                q=choose(self.graph,owner,self.tag,ignored)
                if not q:break
                ignored.add(board(q));self.beats(q,phase='proof-number',force=True)
                planner=Planner44(self,self.graph,min(end-time.monotonic(),self.max44 if j==0 else 20),360,5)
                t=planner.run(q);hid=bytes.fromhex(planner.receipt) if t else None
                finish_task(self.graph,owner,q,hid,dict(path=seq(q),verified=bool(t),**planner.stats))
                joined=[]
                if t:
                    self.hold(q,t);child=q
                    while len(child)>2 and time.monotonic()<end and ok():
                        a=child[:-1];order=self.frozen.get(board(a).hex(),[])[:4]
                        if len(order)!=4 or child[-1] not in order:break
                        item=self.join44(child,dict(order=list(map(co,order))))
                        if not item:break
                        joined.append(item);child=a[:-1]
                    for (v,) in self.graph.db.execute("select path from task where profile=? and status='ready'",(self.graph.id,)):
                        if any(board(v[:i])==board(child) for i in range(4,len(v),2)):ignored.add(board(v))
                self.choices43.clear();self.graph_miss.clear();self.gstats['dfpn_jobs']+=1
                event=dict(event='v44-relay-job',root=seq(self.p),path=seq(q),verified=bool(t),joined=joined,stats=dict(planner.stats))
                self.events7.append(event);V.report(event)
        def store44(self):
            if self.test44:return
            items=[]
            for a,order in self.gaps44.values():
                if board(a[:-1]) in self.memo or self.frozen.get(board(a).hex(),[])[:4]!=order:continue
                miss=[w for w in order if board(a+bytes([w])) not in self.memo]
                if len(miss)==1:items.append(dict(path=seq(a),missing=co(miss[0]),order=list(map(co,order))))
            atomic(R7/('gaps-'+self.tag+'.json'),dict(stats=dict(self.gstats),rows=items,jobs=self.events7))
    return Relay
def test(h):
    with tempfile.TemporaryDirectory(dir=tmpdir) as td:
        folder=Path(td);z=control.install_copy(folder,h)
        s=worker(bytes.fromhex(h),4,155,600)
        s.trace=folder/'trace.json';s.test44=True;s.flush_enabled=False
        s.dfpn_secs=7;s.max44=5;s.jobs44=1
        s.graph.close();s.graph=Graph(4,35,dbcopy)
        try:
            s.before();s.save(force=True)
            b=read(s.snap)
            require(all(b['ranks'].get(k,[])[:len(v)]==v for k,v in z['ranks'].items()),'prefix')
            require(s.r is s.cache44.raw and s.events7 and s.snap.parent==V.RUN and s.cache.parent==N.STATE,'isolation')
            if h=='7052':
                target=moves(read(D/'parent-7052.json')['parent']);k=board(target)
                require(k.hex() in b['shallow'] and k in s.memo and s.hydrated7[seq(target)]==7394,'did not stage')
                require(all(not moves(t['path']).startswith(target) for t in s.events7),'obsolete task')
            return h,dict(events=s.events7,hydrated=s.hydrated7,skipped=len(s.skip7),priorities=len(s.priority44),retained=True)
        finally:s.exports.clear();s.done()
def smoke():
    global worker,tmpdir,dbcopy
    guard();worker=configure()
    control.CHECKPOINT=D/'end-6'/'checkpoint'
    with tempfile.TemporaryDirectory(dir=D) as td:
        tmpdir=Path(td);dbcopy=tmpdir/'smoke.sqlite3'
        orig=Graph();dest=sqlite3.connect(str(dbcopy))
        orig.db.backup(dest);dest.close();orig.close()
        with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:res=dict(pool.map(test,ROOTS,chunksize=1))
    atomic(D/'relay-test.json',dict(signature=sig(),parts=res,ok=len(res)==4))
    print('TESTED',list(res))
if __name__=='__main__':
    if '--smoke' in sys.argv:smoke()
    elif '--run' in sys.argv:
        guard();record=read(D/'relay-test.json')
        require(record['ok'] and record['signature']==sig(),'test changed')
        R7.mkdir(exist_ok=False)
        next43.configure=configure;next43.run(6)
        atomic(R7/'completed.json',read(Y/'round-7.json'))
    else:guard();print('ready for smoke',sig())
