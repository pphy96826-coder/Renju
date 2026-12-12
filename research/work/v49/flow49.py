"""A completed white obligation notifies all active parents on that exact board.
Keep solver and verifier processes separate. Only the deployed referee can commit a parent."""
from view49 import *
import concurrent.futures as cf
def runleaf(args):
    key,q,*_=args
    isolated(args)
    f=J/key/(q.hex()+'.json')
    return q,(read(f)['solved'] if f.exists() else False)
def seal(args):
    p,g=args
    with unit(p,Forge) as u:
        require(u.admissible(p) and u.bind(p,g),'parent rank')
        v=u.save(p,V.from_json(g))
        obj=read(OUT48/(v['digest']+'.json'))
        require(obj['graph']['nodes']==g['nodes'] and obj['nodes']==len(g['nodes']),'proof data')
        k=board(p)
        prior=u.db.execute('SELECT hid FROM proof WHERE h=? AND board=?',(u.h,k)).fetchone()
        if prior is not None and prior[0]!=v['digest'] and not u.already(p):
            u.db.execute('UPDATE proof SET hid=?,n=?,path=? WHERE h=? AND board=? AND hid=?',(v['digest'],v['nodes'],p,u.h,k,prior[0]))
        return p,v
class Bus:
    def __init__(self,u,actions,pool,name):
        self.u=u;self.watch=defaultdict(set);self.pool=pool;self.name=name;self.pending={};self.actions=actions
        self.checked={};self.counters=Counter();self.inflight=set()
        for x,bs in actions.items():
            p=moves(x)
            if len(p)%2 or not u.admissible(p):continue
            for b in bs:
                a=p+moves(b);ws=u.prior(a)
                if len(ws)!=4:continue
                for w in ws:self.watch[board(a+bytes([w]))].add((p,a[-1]))
    def update(self,q):
        self.counters['finished']+=1
        for p,b in sorted(self.watch.get(board(q),())):
            k=board(p)
            if k in self.inflight or self.u.already(p):continue
            self.counters['considered']+=1
            row=attach(self.u,p,b)
            if 'tree' not in row:continue
            g=V.plan_json(p,row['tree'])
            self.inflight.add(k)
            self.pending[self.pool.submit(seal,(p,g))]=p
            print('VERIFY',seq(p),len(g['nodes']),flush=True)
    def drain(self):
        for t,p in list(self.pending.items()):
            if not t.done():continue
            q,v=t.result()
            require(p==q and self.u.already(q),'readback')
            self.inflight.remove(board(q));self.pending.pop(t);self.checked[seq(p)]=v
            self.counters['verified']+=1
            print('COMMIT',seq(p),v['nodes'],flush=True)
            self.update(q)
            self.report()
    def report(self):
        atomic(J/('committed-'+self.name+'.json'),dict(checked=self.checked,stats=dict(self.counters)))
def flow(name,sites,prev,w=15,secs=60,scale=1.65):
    check49();prefix=moves('H8 H9')
    jobs=[];act={}
    with mp.get_context('fork').Pool(6,maxtasksperchild=2) as pool:
        for x,(bs,qs) in zip(sites,pool.map(prepare,sites.items(),chunksize=1),strict=True):
            if bs:act[x]=bs
            jobs.extend(qs)
    atomic(J/('actions-'+name+'.json'),act)
    tasks=list(dict.fromkeys(jobs))
    atomic(J/('jobs-'+name+'.json'),list(map(seq,tasks)))
    actions=extra(priornames+prev+[name])
    actions={s:bs for s,bs in actions.items() if s.startswith('H8 H9') and not len(s.split())%2}
    print('START',name,len(tasks),act,flush=True)
    (J/name).mkdir(exist_ok=True)
    with cf.ProcessPoolExecutor(max_workers=w,mp_context=mp.get_context('fork')) as sol,cf.ProcessPoolExecutor(max_workers=3,mp_context=mp.get_context('fork')) as verify_pool:
        ready={sol.submit(runleaf,(name,q,secs,scale)):q for q in tasks}
        # Fork before opening the reading process's engine pipes.
        verify_pool.submit(time.time).result()
        with unit(prefix,Forge) as u:
            bus=Bus(u,actions,verify_pool,name)
            for x,bs in sites.items():
                p=moves(x)
                if u.already(p):bus.update(p);continue
                for b in bs:
                    a=p+moves(b);ws=u.prior(a)
                    if len(ws)==4 and not any(a+bytes([w]) in tasks for w in ws):bus.update(a+bytes([ws[0]]))
            while ready or bus.pending:
                done,_=cf.wait(list(ready)+list(bus.pending),timeout=3,return_when=cf.FIRST_COMPLETED)
                for t in done:
                    if t not in ready:continue
                    q,ok=t.result();ready.pop(t)
                    if ok:bus.update(q)
                bus.drain()
            bus.report()
    complete49(name,prev)

