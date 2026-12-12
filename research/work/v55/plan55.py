"""Rank historical tactics by residual work. Materialize and recheck every purported join."""
from bridge55 import *
from bench55 import copy_db
from fast55 import Sprint
import fast55
class Plan:
    def __init__(self,f,u):
        self.f=f;self.u=u;self.positions=f.frontier()
        self.rank=ranks55()
        self.actions,proof=loadindex()
        for k,v in proof.items():f.trees.setdefault(k,v)
        self.claims={};self.tried=Counter();self.origins={}
        self.costs={};self.invalid=set();self.errors=Counter()
        fast55.history={k:{b:v[:4] for b,v in a.items()} for k,a in self.actions.items()}
    def solve(self,p):
        k=rt(p);u=self.u
        if u.lookup(p):return []
        if k in self.cache:return self.cache[k]
        if k not in self.actions or len(p)>=34:return [p]
        best=None;price=None
        for b,data in self.actions[k].items():
            if (k,b) in self.invalid:continue
            v,n,_,_,miss=data
            a=p+bytes([b]);ws=self.f.rank[rt(a)]
            require(len(ws)==8 and set(miss)<=set(ws),'wrong historical order')
            # Only this work estimate may use a previous negative. Closing any position requires eight positives.
            for trial in range(2):
                pending={}
                for w in miss:
                    for q in self.solve(a+bytes([w])):pending[rt(q)]=q
                if pending:break
                real=step(u,p,b)
                if not real:
                    self.invalid.add((k,b));break
                if real.get('terminal'):u.memo[k]=('t',b);return []
                require(real['ws']==ws,'changed rank')
                if not real['miss']:
                    z=('g',b,tuple(ws),{w:u.lookup(a+bytes([w])) for w in ws})
                    require(all(z[3].values()),'incomplete AND')
                    u.memo[k]=z;return []
                miss=tuple(real['miss']);data[4]=miss;data[1]=len(miss)
                self.errors['rechecked']+=1
            if not pending:continue
            cost=sum((1+1.5*self.tried[j])*(1.0 if len(q)<18 else .7 if len(q)<32 else 50) for j,q in pending.items())
            cost+=0.055*min(45,v)+(2.3 if v>35-len(p) else 0)
            if price is None or cost<price:price=cost;best=list(pending.values())
        if not best:return [p]
        self.cache[k]=best;return best
    def examine(self):
        self.cache={};todo={}
        for p in self.positions:
            k=rt(p)
            if k in self.claims:continue
            tail=self.solve(p)
            if not tail:
                claim=self.u.issue(p,self.u.lookup(p))
                self.claims[k]=claim
                print('PROVED',seq(p),claim['nodes'],flush=True)
            else:todo[p]=tail
        print('PLAN',len(self.claims),len(todo),sum(map(len,todo.values())),Counter(min(10,len(t)) for t in todo.values()),self.errors,flush=True)
        return todo
    def jobs(self,todo,cap):
        def priority(p):
            i,depth,prefix,single,gain,group=self.rank[rt(p)]
            cost=sum(1+2*self.tried[rt(t)] for t in todo[p])
            return (cost/(1+single*1.8+.6*gain/group+.22*(i>=4)),group,-depth,i,p)
        jobs={};selected=[]
        for p in sorted(todo,key=priority):
            qs=todo[p]
            if any(len(q)>=34 or self.tried[rt(q)]>=2 for q in qs):continue
            if len(jobs)+len(qs)>cap:continue
            for q in qs:jobs.setdefault(rt(q),q)
            selected.append(p)
            if len(jobs)>=cap:break
        print('TARGET',len(selected),len(jobs),dict(Counter(len(q) for q in jobs.values())),flush=True)
        return list(jobs.values())
    def ingest(self,tag):
        supplements(self.f);accepted=0
        for doc in pack(str(HOME55/tag)):
            p=bytes.fromhex(doc['path']);self.tried[rt(p)]+=1
            for cert in doc['proofs']:
                g=cert['graph'];q=bytes(g['path']);reg=required(V,g)
                require(q.startswith(p) and validate8(g,reg,repair8.profile,35).hex()==cert['digest'],'batch integrity')
                require(all(self.f.rank[(q[:2].hex(),bytes.fromhex(a))][:8]==ws for a,ws in reg.items()),'unbound proof')
                def insert(r,t):
                    k=rt(r)
                    if k in self.f.trees:return
                    self.f.trees[k]=t
                    if t[0]=='g':
                        for w,v in t[3].items():insert(r+bytes([t[1],w]),v)
                insert(q,V.from_json(g));accepted+=1
            for d in doc['gaps']:
                a=bytes.fromhex(d['a']);k=rt(a[:-1]);b=a[-1]
                require(self.f.rank[rt(a)][:8]==d['ws'],'wrong gap')
                row=[d['value'],len(d['miss']),1,[],tuple(d['miss'])]
                t=self.actions.setdefault(k,{})
                if b not in t or (row[1],row[0])<(t[b][1],t[b][0]):t[b]=row
                fast55.history.setdefault(k,{})[b]=t[b][:4]
        print('TAKE',tag,accepted,flush=True)
def main():
    guard55();f=restore55();grow(f)
    db=HOME55/'plan.sqlite'
    if not db.exists():copy_db(DB55,db)
    repair8.STORE=seed50.stitch8.STORE=db;supplements(f)
    with tempfile.TemporaryDirectory(dir=HOME55) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Plan(f,u)
            labels=[]
            budgets=[(4.4,92),(5.4,108),(6,112),(7,100),(8,95),(9,84)]
            for j in range(len(budgets)+1):
                guard55();todo=w.examine()
                mark='plan-issued'+str(j);repair51.receipt(w.claims,mark)
                atomic(HOME55/'planning.json',dict(base=HASH54,profile=ident8(),labels=labels+[mark],todo={p.hex():[q.hex() for q in ts] for p,ts in todo.items()}))
                if not todo or j==len(budgets):break
                sec,cap=budgets[j];tasks=w.jobs(todo,cap)
                if not tasks:break
                tag='plan-work'+str(j);root=HOME55/tag
                if not (root/'summary.json').exists():
                    solve50.Adaptive=Sprint
                    work(f,str(root),tasks,{},sec,450,9)
                require(read(root/'plan.json')['tasks']==[p.hex() for p in tasks],'drift')
                w.ingest(tag);labels.append(tag)
            print('END PLAN',len(w.claims),flush=True)
        finally:u.close()
if __name__=='__main__':main()
