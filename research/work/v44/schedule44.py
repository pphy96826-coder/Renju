"""Run the same four active width-4 searches with verified cache and a priority for 3/4 parents."""
from proof44 import *
import live43,next43
from source_h8_width_guard_v24 import scoped_room
from run_v40 import snapshot
import source_h8_width_continue_v23 as C
def preflight():
    x=read(D/'checks.json');cache=read(D/'cache.json')
    require(x['ok'] and cache['stamp']==stamp() and x['sha256']==sha((D/'cache.json').read_bytes()).hex(),'audit')
    for h in ROOTS:
        load_table(h)
        require(x['parts'][h]['exact']==cache['parts'][h]['entries'] and x['parts'][h]['ok'],'coverage')
        require(read(D/('front-'+h+'.json'))['root']==h,'front')
    require(ok() and C.allowed(),'STOP or disk')
    live43.check()
def signature():
    return sha(b''.join((D/'src'/n).read_bytes() for n in ['proof44.py','schedule44.py','check44.py','front44.py'])+
        b''.join((D/('front-'+h+'.json')).read_bytes() for h in ROOTS)+
        (D/'checks.json').read_bytes()+live43.signature().encode()).hex()
def priorities(h):
    deck={}
    for row in read(D/('front-'+h+'.json'))['sites']:
        if row['known'] or len(row['missing'])!=1:continue
        a=moves(row['prefix']);q=a+moves(row['missing'][0])
        require(q[:2].hex()==h and len(q)%2==0 and len(q)<=32,'priority')
        cost={'split':-900,'relay':-800,'focus':-700,'active':-400,'history':-200}[row['kind']]
        deck[q]=(cost-len(q),row)
    return deck
def enqueue(g,h,r,rows):
    eligible=[]
    for q,(cost,row) in rows.items():
        if not reachable(q,r,g.pins):continue
        eligible.append((g.id,q,cost))
    with g.transaction() as db:
        db.executemany("""INSERT INTO task VALUES(?,?,?,'ready','',0,0,NULL,'')
          ON CONFLICT(profile,path) DO UPDATE SET priority=excluded.priority,status='ready'
          WHERE task.status='ready' OR (task.status='open' AND task.attempts<4)""",eligible)
    return len(eligible)
class Planner44(Planner):
    def prior(self,p):
        s=self.s;k=board(p)
        if k in s.memo:return s.memo[k]
        t,source=self.db.fetch(s.cache44,p,s.frozen,True,True)
        if t:self.stats[source]+=1;return t
        return s.exact_prior(p)
def configure44():
    Base=attach(live43.configure())
    class Engine(Base):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.priority44=priorities(self.tag)
            self.dfpn_secs=165
            self.jobs44=9;self.max44=36
            self.gaps44={};self.test44=False
        def cheap_children(self,a,order):
            out=super().cheap_children(a,order)
            if len(order)==4 and 5<=len(a)<=31 and len(self.gaps44)<4096:
                if sum(w in out or board(a+bytes([w])) in self.memo for w in order)>=2:
                    self.gaps44[board(a)]=(a,list(order))
            return out
        def join44(self,q,row):
            a=q[:-1];p=a[:-1];order=self.frozen.get(board(a).hex(),[])[:4]
            if list(map(co,order))!=row['order'] or board(p) in self.memo:return
            children={}
            for w in order:
                child=a+bytes([w]);k=board(child)
                t=self.memo.get(k)
                if not t:
                    t=self.graph.fetch(self.cache44,child,self.frozen,False,True)[0]
                if not t:t=self.exact_prior(child)
                if not t:
                    vc=self.r.ask(child,lines=[],search=True).get('vcf')
                    if vc:t=self._check(child,[tuple(vc)])
                if not t:return
                children[w]=t
            plan=('g',a[-1],tuple(order),children)
            doc=V.plan_json(p,plan)
            try:hid=self.graph.put(self.r,p,doc,self.frozen,'priority44')
            except ValueError:
                self.gstats['join_rejected']+=1;return
            self.hold(p,plan);self.gstats['joined44']+=1
            return dict(path=seq(p),digest=hid.hex(),nodes=len(doc['nodes']))
        def before(self):
            self.preload44()
            if self.dfpn_secs<=0:return
            end=min(self.dead-2,time.monotonic()+self.dfpn_secs)
            owner=uuid.uuid4().hex
            n=enqueue(self.graph,self.tag,self.r,self.priority44)
            V.report(dict(event='v44-start',root=seq(self.p),candidates=n,hits=dict(self.cache44.count)))
            for j in range(self.jobs44):
                if time.monotonic()+1>=end or not ok():break
                q=claim(self.graph,owner,300,self.tag)
                if not q:break
                self.beats(q,phase='proof-number',force=True)
                limit=self.max44 if j==0 else min(19,self.max44)
                solver=Planner44(self,self.graph,min(end-time.monotonic(),limit),320,5)
                t=solver.run(q);hid=bytes.fromhex(solver.receipt) if t else None
                patch=None
                if t:
                    self.hold(q,t)
                    if q in self.priority44:patch=self.join44(q,self.priority44[q][1])
                finish_task(self.graph,owner,q,hid,dict(path=seq(q),verified=bool(t),**solver.stats))
                self.choices43.clear();self.graph_miss.clear()
                self.gstats['dfpn_jobs']+=1
                V.report(dict(event='v44-dfpn',root=seq(self.p),path=seq(q),one_gap=q in self.priority44,
                       verified=bool(t),joined=patch,stats=dict(solver.stats)))
        def store44(self):
            # Save frontier hints separately. Every resolved move is independently
            # replayed upon later import, and the four replies are recomputed.
            candidates=[]
            for a,order in self.gaps44.values():
                if board(a[:-1]) in self.memo:continue
                if self.frozen.get(board(a).hex(),[])[:4]!=order:continue
                missing=[w for w in order if board(a+bytes([w])) not in self.memo]
                if len(missing)==1:candidates.append(dict(path=seq(a),missing=co(missing[0]),order=list(map(co,order))))
            if not self.test44:
                atomic(D/('gaps6-'+self.tag+'.json'),dict(stats=dict(self.gstats),rows=candidates))
        def done(self):
            try:self.store44()
            finally:super().done()
    return Engine
def run():
    preflight()
    test=read(D/'smoke.json')
    require(test['ok'] and test['signature']==signature(),'smoke')
    require(read(C.STATE)['round']==5 and not (D/'completed6.json').exists(),'checkpoint')
    next43.configure=configure44
    next43.run(5)
    atomic(D/'completed6.json',read(Y/'round-6.json'))
if __name__=='__main__':
    if '--run' in sys.argv:run()
    else:preflight();print('PREFLIGHT',signature())
