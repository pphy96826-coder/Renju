"""Prefer full sets of shallow prerequisites; try different Black plans on high-cost critical ancestors."""
from fold59 import *
import fast55
class Replan(Tape):
    def solve(self,p,end):
        k=rt(p)
        if k not in reconsider or self.lookup(p) or board(p) in self.pins or len(p)>=34:
            return super().solve(p,end)
        self.counts['replan']+=1
        z=self.direct(p)
        if z:return z
        # Rank a few alternatives by actual missing White continuations. A heuristic score never proves a node.
        earlier=fast55.history.get(k,{})
        cand={}
        if Local8.query(self,p,630,4):
            for r in self.native.last_rows:cand[r['move']]=(score(r),r.get('pv') or [])
        for v in self.rank8(p[:-2],p[-2]):
            if v==p[-1]:break
            tree=self.lookup(p[:-1]+bytes([v]))
            if tree and tree[0]=='g':cand.setdefault(tree[1],(35-len(p),[]))
        prior=sorted(earlier,key=lambda b:(earlier[b][1],earlier[b][0]))[:2]
        for b in prior:cand.setdefault(b,(earlier[b][0],earlier[b][3]))
        rows={}
        for b,(value,line) in cand.items():
            if time.monotonic()>=end:break
            d=self.tryaction(p,b,value)
            if not d:continue
            if d.get('terminal'):return ('t',b)
            if not d['miss']:
                a=p+bytes([b]);kids={v:self.lookup(a+bytes([v])) for v in d['ws']}
                require(all(kids.values()),'not complete')
                return ('g',b,tuple(d['ws']),kids)
            rows[b]=[value,len(d['miss']),1,line]
        if not rows:return super().solve(p,end)
        def key(b):
            value,m,_,_=rows[b]
            return (value>35-len(p),m+(3 if b in earlier else 0)+.15*min(35,value),b)
        ordered=sorted(rows,key=key)
        try:
            for index,b in enumerate(ordered[:2]):
                if time.monotonic()>=end:return
                fast55.history[k]={b:rows[b]}
                self.counts['alt']+=int(b not in earlier)
                limit=end if index or len(ordered)==1 else time.monotonic()+.62*(end-time.monotonic())
                candidate=super().solve(p,limit)
                if candidate:return candidate
        finally:
            if earlier:fast55.history[k]=earlier
            else:fast55.history.pop(k,None)
def propose(w,todo,cap,turn):
    global reconsider
    reconsider=set();tasks={}
    num=Counter(rt(t) for ts in todo.values() for t in ts)
    def order(p):
        i,depth,prefix,single,gain,group=w.rank[rt(p)]
        value=1+1.6*single+.9*gain/group+.65*(i>=4)+.14*min(8,depth-6)
        cost=sum((1+1.55*w.tried[rt(t)])/num[rt(t)] for t in todo[p])
        return (cost/value,-single,-gain,group,i,p)
    ordered=sorted(todo,key=order)
    for p in sorted(ordered,key=lambda p:(-w.rank[rt(p)][3],-w.rank[rt(p)][4],order(p))):
        if len(tasks)>=min(15,cap//5):break
        k=rt(p);i,dep,pre,s,g,_=w.rank[k]
        if not w.tried[k] and ((s and len(todo[p])>4) or (i>=4 and len(todo[p])>=12)):
            tasks[k]=p;reconsider.add(k)
    chosen=0
    for p in ordered:
        if rt(p) in reconsider:continue
        ts=todo[p]
        if any(w.tried[rt(q)]>=2 or len(q)>=34 for q in ts):continue
        fresh={rt(q):q for q in ts if rt(q) not in tasks}
        if len(tasks)+len(fresh)>cap:continue
        tasks.update(fresh);chosen+=1
    for p in ordered:
        if len(tasks)>=cap:break
        if rt(p) not in tasks and not w.tried[rt(p)]:
            tasks[rt(p)]=p;reconsider.add(rt(p))
    print('PROPOSALS',turn,len(tasks),chosen,len(reconsider),flush=True)
    return sorted(tasks.values(),key=lambda q:(rt(q) not in reconsider,-num[rt(q)],w.f.rank[rt(q[:-1])].index(q[-1]),q))
def run(f,w):
    labels=[];reports=[];budgets=[(5,108),(5,108),(6,108),(6,108),(7,98),(7,98),(7,90),(8,90)]
    for i in range(len(budgets)+1):
        guard59()
        todo=w.examine()
        name='focus-issued'+str(i);repair51.receipt(w.claims,name)
        print('STEP',i,len(w.claims),sum(w.rank[k][0]>=4 for k in w.claims),len(todo),sum(map(len,todo.values())),flush=True)
        record=dict(base=HASH58,profile=ident8(),inputs=list(labels),labels=[name],summary=list(reports),todo={p.hex():[q.hex() for q in ts] for p,ts in todo.items()})
        atomic(HOME59/'focus.json',record)
        if i==len(budgets) or not todo:break
        sec,cap=budgets[i];tasks=propose(w,todo,cap,i)
        if not tasks:break
        name='focus-work'+str(i);folder=HOME59/name
        if not (folder/'summary.json').exists():
            solve50.Adaptive=Replan
            work(f,str(folder),tasks,{},sec,450,12)
        require(read(folder/'plan.json')['tasks']==[q.hex() for q in tasks],'changed')
        w.ingest(str(folder));labels.append(name)
        counts=Counter()
        for x in pack(str(folder)):
            c=x['counts']
            counts.update(tasks=1,solved=int(x['closed']),picks=c.get('strong_pick',0),sibling=c.get('root_sibling',0),tape=c.get('tape_offer',0),
                          replan=c.get('replan',0),switched=c.get('alt',0),alt_closed=int(c.get('replan',0)>0 and x['closed']))
        reports.append(dict(counts));print('HINTS',name,counts,flush=True)
    guard59();require(not (HOME59/'joint.json').exists(),'sealed')
    repair51.receipt(w.claims,'joint-issued');record['labels']=['joint-issued'];atomic(HOME59/'joint.json',record)
    print('END FOCUS',len(w.claims),flush=True)

