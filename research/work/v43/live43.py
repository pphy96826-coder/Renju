"""v43 integrated runtime. The v21 driver remains responsible for locks and final receipts."""
from jobs import *
import live42,source_h8_width_continue_v23 as C
from run_v40 import snapshot
import argparse,traceback

def configure():
    Base=live42.runner('library')
    screen=read(Y/'screen.json');picks=read(Y/'picks.json')
    require(screen['boards']==len(picks) and screen['ranking_only'],'feature cache')
    class Live(Base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            require(self.width==4 and self.max_ply==35 and self.adaptive,'profile')
            self.graph=Graph(4,35)
            self.gstats=collections.Counter()
            self.graph_miss=set();self.zones={};self.gstarts=time.monotonic()
            self.choices43={};self.migration_left=[220]
            self.dfpn_secs=60
            self.queued={};self.nextsave=time.monotonic()+40
            self.flush_enabled=True
        def suggest(self,p):
            k=board(p)
            if k in self.choices43:return self.choices43[k]
            ordered=[]
            for b,cost,pn,dn in self.graph.db.execute('SELECT move,cost,pn,dn FROM hint WHERE profile=? AND pos=? ORDER BY (dn=0),pn,cost LIMIT 5',(self.graph.id,sha(k))):
                if dn!=0:ordered.append(b)
            if ordered:self.gstats['cost_ranked']+=1
            self.choices43[k]=ordered
            return ordered
        def options(self,p,related=True):
            base=super().options(p,related)
            if not hasattr(self,'graph') or not related or self.h.get(board(p)):return base
            cheap=self.suggest(p)
            feature=picks.get(board(p).hex(),[])
            if feature:self.gstats['feature_hits']+=1
            # A single geometry hint after the first native candidate. Hints
            # never alter legal sets, book pins, white rank or the proof gate.
            return [m for m in dict.fromkeys(cheap[:2]+base[:1]+feature[:1]+base[1:]+feature[1:])
                if m not in p and V.in_area(m,p)]
        def exact_prior(self,p):
            known=super().exact_prior(p)
            if known:return known
            k=board(p)
            if k not in self.graph_miss:
                t,kind=self.graph.fetch(self.r,p,self.frozen,True,True)
                if t:
                    self.gstats[kind]+=1
                    return t
                self.graph_miss.add(k)
                if len(self.graph_miss)>5000:self.graph_miss.clear()
            return None
        def _lookup(self,q):
            t=super()._lookup(q)
            if t:return t
            key=board(q[:-1])
            if key not in self.zones:
                self.zones[key]=self.graph.zone(q[:-1])
            lines=[t for t,m in self.zones[key] if (m>>q[-1])&1]
            if lines:
                z=self._check(q,lines)
                if z:self.gstats['zone_replays']+=1;return z
        def cheap_children(self,a,white):
            # Existing verified DAG children go first, even if they are non-VCF.
            out={}
            for w in white:
                q=a+bytes([w]);k=board(q)
                t=self.memo.get(k)
                if not t and len(q)<=30 and k not in self.graph_miss and self.graph.options(q,1):
                    t=self.exact_prior(q)
                    if t:self.memo[k]=t
                if t and t[0]=='g':out[w]=t
            rest=[w for w in white if w not in out]
            if rest:out.update(super().cheap_children(a,rest))
            donors=[t for t in out.values() if t[0]=='g']
            if donors and self.migration_left[0]>0 and len(a)>=11:
                for w in white:
                    if w in out or time.monotonic()>=self.dead:continue
                    q=a+bytes([w])
                    t=migrate(self,q,donors[0],self.migration_left,self.gstats)
                    if t:
                        self.memo[board(q)]=t;out[w]=t
                        self.queued[board(q)]=(q,t)
            # v21 cheap_children only accepts tactical leaves. Verified general
            # plans are consumed by the memo fast path of phase_search.
            return out
        def hold(self,p,z):
            if z[0]=='g' and len(self.queued)<2000:self.queued[board(p)]=(p,z)
            return super().hold(p,z)
        def flush(self,seconds):
            if not self.flush_enabled:return
            end=time.monotonic()+seconds
            for k,(q,t) in sorted(list(self.queued.items()),key=lambda row:len(row[1][0])):
                if time.monotonic()>=end or not room():break
                self.queued.pop(k,None)
                if self.graph.options(q,1):continue
                g=V.plan_json(q,t)
                if len(g['nodes'])>1500:continue
                self.graph.put(self.r,q,g,self.frozen,'live43')
                self.gstats['verified_exports']+=1
        def beats(self,*args,**kw):
            super().beats(*args,**kw)
            if time.monotonic()>=self.nextsave:
                self.nextsave=time.monotonic()+45
                self.flush(.45)
                V.report(dict(event='graph43-runtime',root=seq(self.p),stats=dict(self.gstats),pending=len(self.queued)))
        def before(self):
            super().before()
            if self.dfpn_secs<=0:return
            # Allocate a bounded portion of the original time and engine budget.
            end=min(self.dead-2,time.monotonic()+self.dfpn_secs)
            owner=uuid.uuid4().hex
            for _ in range(3):
                if time.monotonic()+1>=end or not room():break
                q=claim(self.graph,owner,180,self.tag)
                if not q:break
                self.beats(q,phase='proof-number',force=True)
                planner=Planner(self,self.graph,min(end-time.monotonic(),24),220,4)
                t=planner.run(q)
                receipt=bytes.fromhex(planner.receipt) if t else None
                if t:self.hold(q,t)
                finish_task(self.graph,owner,q,receipt,dict(path=seq(q),verified=bool(t),**planner.stats))
                self.choices43.clear();self.graph_miss.clear()
                self.gstats['dfpn_jobs']+=1
                V.report(dict(event='graph43-dfpn',root=seq(self.p),path=seq(q),verified=bool(t),stats=dict(planner.stats)))
        def done(self):
            try:
                self.flush(8)
                V.report(dict(event='graph43-end',root=seq(self.p),stats=dict(self.gstats)))
            finally:
                self.graph.close()
                super().done()
    return Live

def check():
    db=Graph()
    try:
        require(db.db.execute('PRAGMA quick_check').fetchone()==('ok',),'database check')
        require(db.db.execute('PRAGMA foreign_key_check').fetchone() is None,'broken edge')
        require(read(Y/'regression.json')['ok'],'regression')
        for h in ROOTS:
            t=read(Y/('smoke-'+h+'.json'))
            require(t['ok'] and t['dfpn'] and t['signature']==signature(),'smoke mismatch')
    finally:db.close()
def signature():
    return sha(b''.join(p.read_bytes() for p in sorted((Y/'src').glob('*.py')) if p.name in
       ['live43.py','graph43.py','planner.py','jobs.py','screen43.py'])).hex()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',action='store_true');ap.add_argument('--after',type=int)
    args=ap.parse_args()
    if not args.run:check();configure();return
    if args.after:
        require(args.after>1,'invalid pid')
        end=time.monotonic()+540
        while (Path('/proc')/str(args.after)).exists():
            current=read(C.STATE)
            require(room() and time.monotonic()<end and current['width']==4 and current['round']==4,'round changed')
            time.sleep(4)
    with (V.L.W/'supervisor.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        st=read(C.STATE);m=read(MAIN/'manifest.json')
        require(m['active']==0 and m['width']==4 and st['state']=='paused' and st['round']==4 and
             st['reason']=='v42 该轮完成，保留断点' and not st.get('error') and not C.stats().get('error'),'pause guard')
        check();V.Search=configure()
        with (V.L.W/'run.lock').open('a+') as guard:
            fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
            snapshot(Y/('before-5-'+str(time.time_ns())))
        require(room() and C.allowed(),'disk/stop')
        seed(35)
        graph=Graph()
        with graph.transaction() as db:
            db.execute("""UPDATE task SET status='ready',priority=priority+2 WHERE profile=? AND status='open' AND attempts<3""",(graph.id,))
        graph.close()
        before=C.stats();C.save('running','v43 共享证明图与 DF-PN，宽度 4，35 手',5,before)
        try:V.run(1150,2100,1)
        except BaseException:
            C.save('paused','v43 搜索异常，保留断点',5);raise
        after=C.stats();why='v43 本轮完成，保留断点'
        if after.get('error'):why='v43 该轮报错，保留断点'
        elif after['width']>4:why='宽度 4 完成，暂停在下一宽度'
        C.save('paused',why,5,after);atomic(Y/'round-5.json',dict(before=before,after=after,reason=why))
        if after.get('error'):raise RuntimeError(after['error'])
if __name__=='__main__':main()
