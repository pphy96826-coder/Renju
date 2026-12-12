"""Partition the remaining AND nodes by the cheapest unrefuted continuation with exact-board merging."""
from wave67 import *
def recover(f,labels):
    src=loadlabels(f,labels)
    for field in ['spread-plan.json']:
        if (D67/field).exists():
            for d in read(D67/field):
                a=bytes.fromhex(d['p'])+bytes([d['b']])
                src[rt(a[:-1])].setdefault(d['b'],dict(a=a.hex(),value=d['estimate'] if 'estimate' in d else 30,ws=d['ws'],miss=d['miss']))
    return src
class Solver:
    def __init__(self,f,u,src):
        self.f=f;self.u=u;self.src=src;self.cache={}
        self.visits=Counter();self.stuck=set()
    def load(self,labels):
        for n in labels:
            for h in read(D67/n/'plan.json')['tasks']:self.visits[rt(bytes.fromhex(h))]+=1
    def expand(self,q):
        f=self.f;u=self.u;k=rt(q)
        if u.lookup(q):return {}
        if k in self.cache:return self.cache[k]
        if k not in self.src or len(q)>=34:return {k:q}
        best=None;price=None;force=tactic.block(q)
        for b,d in sorted(self.src[k].items(),key=lambda e:(len(e[1]['miss']),e[1]['value'])):
            a=q+bytes([b])
            if force is not None and b!=force or tactic.refutes(q,b,d['ws']) is not None:continue
            if counter63.cut(q,b,d['ws'],lambda z,c:f.rank.get(rt(z+bytes([c])),[])[:8]):continue
            require(f.rank[rt(a)][:8]==d['ws'],'stale rank')
            left={}
            for w in d['miss']:
                x=a+bytes([w])
                if not u.lookup(x):left.update(self.expand(x))
            if not left:
                real=step(u,q,b)
                if not real or real.get('terminal'):continue
                require(real['ws']==d['ws'],'rank changed')
                if not real['miss']:
                    t=graft(u,q,b,d['ws']);require(t,'failed join')
                    f.trees[k]=t;self.cache[k]={}
                    return {}
                for w in real['miss']:left.update(self.expand(a+bytes([w])))
                if not left:
                    t=graft(u,q,b,d['ws']);require(t,'lost merge');f.trees[k]=t;self.cache[k]={}
                    return {}
            cost=sum((1+2*self.visits[j])*(.88 if len(p)>12 else 1) for j,p in left.items())
            if any(len(p)>=34 or tactic.exclude(p) for p in left.values()):continue
            cost+=max(0,min(45,d['value']))*.014
            if price is None or cost<price:price=cost;best=left
        if not best:
            self.stuck.add(k);best={k:q}
        self.cache[k]=best;return best
    def inspect(self):
        self.cache={};self.stuck=set();choices=[]
        for p,opts in covered(self.f):
            for n,rank,b,missing,o in opts:
                byroot=[]
                for q in missing:
                    terms=self.expand(q)
                    if terms:byroot.append((q,list(terms.values())))
                choices.append((p,b,byroot))
        self.f.trees.update(self.u.memo)
        return choices
    def jobs(self,rows,cap):
        groups={};seen=Counter();best=defaultdict(lambda:1e8)
        for p,b,missing in rows:
            for q,terms in missing:
                m=sum((1+1.8*self.visits[rt(t)]) for t in terms)
                if any(len(t)>=34 or tactic.exclude(t) for t in terms):m+=300
                score=m*(1+.65*(len(missing)-1))*(.42 if p[1]==97 else 1)
                if score<best[rt(q)]:groups[rt(q)]=(q,terms,score);best[rt(q)]=score
                for t in terms:seen[rt(t)]+=1
        todo={};picked=[]
        for q,ts,cost in sorted(groups.values(),key=lambda g:(g[2],g[0])):
            if cost>=200:continue
            available=[t for t in ts if self.visits[rt(t)]<2 and not self.u.lookup(t)]
            if not available or len(available)+len(todo)>cap:continue
            for t in sorted(available,key=lambda x:-seen[rt(x)]):todo.setdefault(rt(t),t)
            picked.append([q.hex(),[t.hex() for t in available]])
        return list(todo.values()),picked
def encode(rows):return [[p.hex(),b,[[q.hex(),[r.hex() for r in terms]] for q,terms in missing]] for p,b,missing in rows]
def planagain(f,labels,mark,cap):
    src=recover(f,labels)
    with engine() as u:
        op=Solver(f,u,src);op.load(labels)
        rows=op.inspect();paths,sel=op.jobs(rows,cap)
        atomic(D67/(mark+'-tree.json'),dict(rows=encode(rows),selected=sel))
        print('PARTITION',mark,len(paths),len(sel),len(op.stuck),flush=True)
        for p,b,missing in rows:
            if len(missing)>2:continue
            print('NEAR',seq(p+bytes([b])),[(seq(q[-1:]),len(a)) for q,a in missing],flush=True)
        return paths
def run():
    f=begin()
    labels=['retry','safety','spread']
    for j in range(2):
        if (D67/'ties.json').exists() and 'breadth' not in labels:labels.append('breadth')
        label='pool'+str(j)
        paths=planagain(f,labels,label,82)
        if not paths:break
        runbatch(f,label,paths,12 if j==0 else 14,14)
        labels.append(label)
        src=actions(labels)
        with engine() as u:Solver(f,u,src).inspect()
        details(f,'progress'+str(j))
        atomic(D67/'waves.json',dict(labels=labels))
    print('END DEEP',labels,flush=True)
if __name__=='__main__':run()
