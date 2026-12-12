"""Black-side iterative re-evaluation and soft rollback in the active OR search."""
from route63 import *
from choose62 import priority
from patch60 import Focus
from pilot50 import score
LIMITS=(1200,520,180)
AGAIN=2100
CHANGE=2400
retired={}
class DeepBlack(Focus):
    def task50(self,p,sec,ms):
        self.events=[];self.scores={};self.bans={};self.deadline=time.monotonic()+sec
        report=super().task50(p,sec,ms)
        report['risk']=self.events
        return report
    def evaluate(self,p,ms,avoid=(),k=1):
        tick=time.monotonic();self.counts['black']+=1
        rows=measure(self,p,ms,k,avoid)
        self.counts['query_ms']+=round(1000*(time.monotonic()-tick))
        for row in rows:
            pv=row['pv'] or []
            for i in range(2,len(pv),2):
                q=p+bytes(pv[:i])
                if len(q)>34 or len(set(q))<len(q) or max(q)>=225:break
                self.hints[rt(q)].setdefault(pv[i],10000-i)
        return rows
    def query_one(self,p,ms):
        x=self.scores.get(rt(p))
        if not x or x['ms']<ms:
            x=next(iter(self.evaluate(p,ms)),None)
            self.scores[rt(p)]=x
        return x
    def probe(self,p,ms):
        budget=LIMITS[1 if len(p)<=self.depth+4 else 2]
        budget=min(budget,max(25,int(900*(self.deadline-time.monotonic()))))
        x=self.query_one(p,budget)
        return [x] if x else []
    def tryaction(self,p,b,v):
        k=rt(p)
        if b in retired.get(k,()) or b in self.bans.get(k,()):return
        d=super().tryaction(p,b,v)
        if d and not d.get('terminal') and counter63.cut(p,b,d['ws'],lambda q,c:repair8.forest.rank.get(rt(q+bytes([c])),[])[:8]):
            self.counts['cut']+=1
            return
        return d
    def monitor(self,p,b,d,x,end,depth):
        # The strongest reply without a proof is a cheap early warning.
        w=d['miss'][0];q=p+bytes([b,w])
        if len(q)>32 or not x or time.monotonic()>=end:return
        y=self.query_one(q,LIMITS[1])
        self.counts['pairs']+=1
        if not trigger(x,y):return
        event=dict(p=p.hex(),b=b,w=w,before=x,after=y,delta=drop(x,y),confirmed=False,alternatives=[])
        self.events.append(event)
        # Finish confirmation and the alternative query together, even if the soft deadline expires.
        x2=next(iter(self.evaluate(p,AGAIN)),None)
        y2=next(iter(self.evaluate(q,AGAIN)),None)
        self.scores[rt(p)]=x2;self.scores[rt(q)]=y2
        event.update(pre2=x2,post2=y2,delta2=drop(x2,y2),confirmed=trigger(x2,y2))
        if not event['confirmed']:return
        k=rt(p);avoid=set(retired.get(k,()))|self.bans.get(k,set())|{b}
        opts=self.evaluate(p,CHANGE,sorted(avoid),3)
        for row in opts:
            c=row['move'];z=self.tryaction(p,c,score(row))
            row['valid']=bool(z)
            if z:row.update(ws=z['ws'],miss=z['miss'])
        event['alternatives']=opts
        viable=[z for z in opts if z['valid']]
        if viable:
            self.bans.setdefault(k,set()).add(b)
            self.counts['rollback']+=1
            return viable
    def visit(self,p,end,donor,pv,depth):
        if self.lookup(p):return self.lookup(p)
        if time.monotonic()>=end or defense.exclude(p):return
        if depth>=2 or len(p)>=32 or board(p) in self.pins or defense.block(p) is not None:
            return super().visit(p,end,donor,pv,depth)
        k=rt(p)
        if not depth:
            t=self.direct(p)
            if t:return t
        x=self.query_one(p,LIMITS[0 if depth==0 else 1])
        if not depth and x:
            self.counts.update(root_ms=round(1000*x['seconds']),root_depth=x.get('depth') or 0,deep_root=1)
        queue=[x] if x else []
        if retired.get(k):queue=self.evaluate(p,CHANGE,sorted(retired[k]),3)
        if donor and donor[0]=='g':queue.append(dict(move=donor[1]))
        if pv:queue.append(dict(move=pv[0],pv=pv))
        hist=fast55.history.get(k,{})
        for b in sorted(hist,key=lambda b:fast55.ranked(hist[b],len(p)))[:2]:queue.append(dict(move=b))
        checked=False
        while queue:
            r=queue.pop(0);b=r['move']
            if (k,b) in self.visited or b in p or not V.in_area(b,p):continue
            self.visited.add((k,b))
            d=self.tryaction(p,b,score(r))
            if not d:continue
            if d.get('terminal'):self.memo[k]=('t',b);return self.memo[k]
            if d['miss'] and not checked:
                checked=True
                opts=self.monitor(p,b,d,x,end,depth)
                if opts:
                    # Re-score new moves under all eight defenses; use the previous continuation only as a hint.
                    queue=sorted(opts,key=lambda z:(bool(z['miss']),score(z),len(z['miss'])))+queue
                    continue
            kids={};line=r.get('pv') or [];sibling=None
            until=end if not queue else end-.22*max(0,end-time.monotonic())
            for w in d['ws']:
                q=p+bytes([b,w]);kid=self.lookup(q)
                if not kid:
                    via=donor[3].get(w) if donor and donor[0]=='g' and donor[1]==b else sibling
                    kid=self.visit(q,until,via,line[2:] if line[:2]==[b,w] else [],depth+1)
                if not kid:break
                kids[w]=kid
                if kid[0]=='g':sibling=kid
            if len(kids)==8:
                self.memo[k]=('g',b,tuple(d['ws']),kids)
                return self.memo[k]
            if time.monotonic()>=end:break
def targets(w,todo,cap,turn):
    tasks={};seen=set();counts=Counter()
    def add(q,label):
        k=rt(q)
        if len(tasks)>=cap or k in tasks or w.u.lookup(q) or len(q)>=34 or defense.exclude(q) or w.tried[k]:return
        tasks[k]=q;counts[label]+=1
    byrank=priority(w,todo)
    for r in read(HOME63/'rerouted.json')['rows']:
        if not r.get('retired'):continue
        p=bytes.fromhex(r['p'])
        if w.u.lookup(p):continue
        if turn==0:add(p,'switched')
        ts=w.solve(p)
        if len(ts)<=8 and counts['repair']<cap//3:
            for q in ts:add(q,'repair')
    for p in byrank:
        if any(defense.exclude(q) or len(q)>=34 for q in todo[p]):continue
        if len(tasks)+len(todo[p])>cap:continue
        for q in todo[p]:add(q,'group')
    for p in byrank:
        for q in todo[p]:add(q,'extra')
    print('TARGETS',counts,flush=True)
    return list(tasks.values())
def batch63(w,todo):
    global retired
    labels=[];stats=[];progress=[]
    for i,(sec,cap) in enumerate([(12,60),(12,72),(14,72),(15,72)]):
        locked63();retired=w.retired
        name='deep-'+str(i);dest=HOME63/name
        tasks=targets(w,todo,cap,i)
        if (dest/'plan.json').exists():tasks=[bytes.fromhex(h) for h in read(dest/'plan.json')['tasks']]
        if not tasks:break
        solve50.Adaptive=DeepBlack
        if not (dest/'summary.json').exists():work(w.f,str(dest),tasks,{},sec,LIMITS[0],12)
        labels.append(name);w.ingest(str(dest))
        c=Counter()
        for doc in pack(str(dest)):
            c.update(doc['counts'])
            for r in doc['risk']:
                if not r['confirmed'] or not any(a['valid'] for a in r['alternatives']):continue
                k=rt(bytes.fromhex(r['p']));w.retired[k].add(r['b']);w.invalid.add((k,r['b']))
                fast55.history.get(k,{}).pop(r['b'],None)
        todo=refresh(w);stats.append(summaries(dest))
        progress.append(dict(label=name,claims=len(w.claims),leaves=sum(map(len,todo.values())),counts=dict(c)))
        print('PROGRESS',progress[-1],flush=True)
        atomic(HOME63/'active.json',dict(base=HASH62,budgets=LIMITS,confirm=AGAIN,change=CHANGE,progress=progress,cuts=w.cuts))
        repair51.receipt(w.claims,'step-issued'+str(i))
        if not todo or (HOME63/'FINISH').exists():break
    locked63()
    require(not (HOME63/'joint.json').exists(),'sealed')
    repair51.receipt(w.claims,'joint-issued')
    atomic(HOME63/'joint.json',dict(base=HASH62,profile=ident8(),inputs=labels,labels=['joint-issued'],summary=stats,todo=pack_todo(todo)))
    print('END BLACK',len(w.claims),flush=True)
if __name__=='__main__':run63(batch63)
