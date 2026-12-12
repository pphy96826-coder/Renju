"""Derive reachable AND/OR arcs from frozen after-Black boards, bypassing legacy path truncation.
Inferred edges are candidates only. Recheck every Black action, frozen order and all four children."""
from schedule44 import *
from functools import lru_cache
def derive(root,ranks):
    left,right=set(root[::2]),set(root[1::2]);acts=collections.defaultdict(list)
    for encoded,order in ranks.items():
        if len(order)<4:continue
        z=bytes.fromhex(encoded)
        if len(z)>32 or len(z)<=len(root):continue
        cut=z.index(255)
        if 2*cut!=len(z) or not left<=set(z[:cut]) or not right<=set(z[cut+1:]):continue
        for i,b in enumerate(z[:cut]):
            if b not in left:acts[z[:i]+z[i+1:]].append((b,tuple(order[:4])))
    return acts
class Cascade:
    def __init__(self,h,s,q,db):
        self.h=h;self.s=s;self.db=db;self.root=q
        self.rr=Replay(s.r,load_table(h))
        self.actions=derive(q,s.frozen)
        self.parents={};self.where={};self.up=collections.defaultdict(set)
        self.tried=collections.Counter();self.weights={};self.cn=collections.Counter()
        self.new=[];self.resolved={};self.todo=[];self.has={k for k, in db.db.execute('select distinct pos from witness where profile=?',(db.id,))}
    def ready(self,p):
        k=board(p)
        if k in self.resolved:return True
        if sha(k) not in self.has:return False
        t,_=self.db.fetch(self.rr,p,self.s.frozen,False,True)
        if not t:return False
        self.resolved[k]=self.s.memo[k]=t
        self.cn['reused']+=1
        return True
    def expand(self,p):
        k=board(p)
        if k in self.where:return
        self.where[k]=p
        if self.ready(p):return
        acts=[]
        for b,order in self.actions.get(k,()):
            if not ok():raise RuntimeError('STOP')
            pin=self.s.h.get(k)
            if pin and b!=pin[0]:continue
            if not V.in_area(b,p) or b in p:continue
            replies=check_action(self.rr,p,b)
            if replies is None:self.cn['illegal']+=1;continue
            if not replies:
                self.save(p,('t',b),'terminal');return
            a=p+bytes([b])
            if self.s.frozen.get(board(a).hex(),[])[:4]!=list(order):continue
            if len(set(order))!=4 or not all(w in replies and V.in_area(w,a) for w in order):continue
            kids=[]
            for w in order:
                q=a+bytes([w]);kk=board(q);self.up[kk].add(k);kids.append(kk)
                self.expand(q)
            acts.append((b,order,kids))
            self.cn['actions']+=1
        if acts:self.parents[k]=acts
        elif len(p)<32:self.todo.append(p)
    def save(self,p,t,kind):
        k=board(p)
        if k in self.resolved:return
        doc=V.plan_json(p,t)
        try:hid=self.db.put(self.s.r,p,doc,self.s.frozen,'cascade44-'+kind)
        except ValueError as exc:
            if 'rank' not in str(exc) and 'prefix' not in str(exc):raise
            self.cn['conflict']+=1;return
        self.resolved[k]=self.s.memo[k]=t
        self.new.append(dict(path=seq(p),kind=kind,digest=hid.hex(),nodes=len(doc['nodes'])))
        self.cn[kind]+=1
    def join(self):
        for k in sorted(self.parents,key=len,reverse=True):
            if k in self.resolved:continue
            for b,order,kids in self.parents[k]:
                if all(z in self.resolved for z in kids):
                    self.save(self.where[k],('g',b,order,{w:self.resolved[z] for w,z in zip(order,kids)}),'parent')
                    if k in self.resolved:break
    def tactical(self,end):
        seen=0
        for p in sorted(self.todo,key=len):
            if seen>=360 or time.monotonic()>end or not ok():break
            ans=self.s.r.ask(p,lines=[],search=True).get('vcf')
            seen+=1
            if ans:
                t=self.s._check(p,[tuple(ans)])
                if t:self.save(p,t,'tactical')
        self.cn['tactical_calls']+=seen
    def route(self):
        @lru_cache(None)
        def pick(k):
            if k in self.resolved:return (0,())
            if k not in self.parents:
                return (1+self.tried[k]*4+int(len(k)>=33)*20,(k,))
            rows=[]
            for b,order,kids in self.parents[k]:
                sub=[pick(ch) for ch in kids];score=sum(x[0] for x in sub)
                leaves=tuple(dict.fromkeys(z for _,ls in sub for z in ls))
                if leaves:rows.append((score,leaves[:80]))
            if rows:
                best=min(rows,key=lambda t:(t[0],len(t[1])))
                if best[0]>10 and self.tried[k]==0 and len(k)>=15:return (8,(k,))
                return best
            return 12,(k,)
        score,target=pick(board(self.root))
        return score,[self.where[k] for k in target]
    def run(self,budget):
        s=self.s;start=time.monotonic()
        self.expand(self.root)
        self.join()
        self.tactical(min(start+budget*.35,time.monotonic()+22))
        self.join()
        actions=[];end=start+budget
        stats=dict(actions=self.cn['actions'],positions=len(self.where),existing=self.cn['reused'])
        def report(done):
            score,gaps=self.route()
            z=dict(phase='done' if done else 'search',root=self.h,target=seq(self.root),initial=stats,stats=dict(self.cn),
                   elapsed=round(time.monotonic()-start,2),new=self.new,closed=board(self.root) in self.resolved,
                   gaps=list(map(seq,gaps)),work=actions)
            atomic(D/('cascade-'+self.h+'.json'),z)
        report(False)
        for step in range(15):
            if time.monotonic()+1>end or not ok():break
            score,gaps=self.route()
            if not gaps:break
            p=min(gaps,key=lambda q:(self.tried[board(q)],-len(q)))
            k=board(p)
            if self.tried[k]>=2:break
            self.tried[k]+=1
            s.dead=min(end,time.monotonic()+min(25,11+self.tried[k]*4))
            s.deadmemo.clear();s.hole=None;s.cautious=False
            if self.ready(p):self.join();continue
            before=len(s.memo);t=s.phase_search(p,(36-len(p))//2)
            if t:self.save(p,t,'search')
            # Reuse all solved descendants on the reconstructed route, even when
            # a parent ran out of time. Only verified roots are added.
            for z in list(s.memo):
                if z in self.where and z not in self.resolved:
                    self.save(self.where[z],s.memo[z],'rescue')
            self.join()
            actions.append(dict(path=seq(p),solved=bool(t),effort=score,added=len(s.memo)-before,hole=s.hole))
            report(False)
        report(True)
        print('CASCADE',self.h,dict(self.cn),'closed',board(self.root) in self.resolved,flush=True)
def work(args):
    h,secs=args
    deck=priorities(h);q=min(deck,key=lambda p:deck[p][0])
    db=Graph()
    try:
        with sandbox(q[:2],35,secs+45) as s:
            require(reachable(q,s.r,s.h),'bad initial branch')
            Cascade(h,s,q,db).run(secs)
    finally:db.close()
if __name__=='__main__':
    with (D/'cascade.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(ok(),'STOP')
        roots=sys.argv[2:] or list(ROOTS)
        with mp.get_context('fork').Pool(min(3,len(roots))) as pool:
            pool.map(work,[(h,int(sys.argv[1])) for h in roots])
        print('DONE')
