"""Try interrupted donor continuations first. Use exact positive witnesses and a separate tactical filter on plans."""
from join60 import *
import fastdead59 as defense
from collections import defaultdict,Counter
import types
class Focus(Tape):
    def tryaction(self,p,b,v):
        d=super().tryaction(p,b,v)
        if not d or d.get('terminal'):return d
        if defense.refutes(p,b,d['miss']) is not None:
            self.counts['discarded_line']+=1
            return
        return d
    def visit(self,p,end,donor,pv,depth):
        k=rt(p);known=self.lookup(p)
        if known:return known
        if time.monotonic()>=end or defense.exclude(p):return
        force=defense.block(p)
        if force is None:return super().visit(p,end,donor,pv,depth)
        self.counts['forced_defense']+=1
        if (k,force) in self.visited:return
        self.visited.add((k,force))
        d=self.tryaction(p,force,35-len(p))
        if not d:return
        if d.get('terminal'):return ('t',force)
        a=p+bytes([force]);kids={}
        for v in d['ws']:
            q=a+bytes([v]);sub=self.lookup(q)
            if not sub:
                hint=donor[3].get(v) if donor and donor[0]=='g' and donor[1]==force else None
                line=pv[2:] if pv[:2]==[force,v] else []
                sub=self.visit(q,end,hint,line,depth+1)
            if not sub:return
            kids[v]=sub
        z=('g',force,tuple(d['ws']),kids);self.memo[k]=z;return z
def prune(self,p):
    k=rt(p)
    if k not in self.filtered and k in self.actions and not self.u.lookup(p):
        need=defense.block(p)
        for b in self.actions[k]:
            if need is not None and b!=need:
                self.invalid.add((k,b));self.errors['ignored_block']+=1
            elif defense.refutes(p,b,self.f.rank[rt(p+bytes([b]))][:8]) is not None:
                self.invalid.add((k,b));self.errors['bad_reply']+=1
        self.filtered.add(k)
    return plan55.Plan.solve(self,p)
def borrowable(w):
    candidates=defaultdict(list)
    for n in ['trial-0','trial-3']:
        for x in pack(str(HOME60/n)):
            p=bytes.fromhex(x['path']);key=rt(p)
            for d in x['gaps']:
                a=bytes.fromhex(d['a'])
                if a[:-1]!=p or len(d['miss'])>4:continue
                b=a[-1]
                if d['ws']!=w.f.rank[rt(a)][:8] or defense.refutes(p,b,d['ws']) is not None:continue
                candidates[p].append((b,d['miss'],len(x['proofs'])))
    return candidates
def explore(w,bundle):
    todo={};w.cache={};out=[]
    for p,actions in bundle.items():
        if rt(p) in w.claims or w.u.lookup(p):continue
        for b,miss,n in sorted(actions,key=lambda r:len(r[1])):
            a=p+bytes([b]);d=step(w.u,p,b)
            if d is None or d.get('terminal'):continue
            for v in d['miss']:w.solve(a+bytes([v]))
            d=step(w.u,p,b)
            if not d['miss']:
                kids={v:w.u.lookup(a+bytes([v])) for v in d['ws']}
                require(all(kids.values()),'insufficient replies')
                w.u.memo[rt(p)]=('g',b,tuple(d['ws']),kids);out.append(p.hex())
                break
            todo[a]=[a+bytes([v]) for v in d['miss']]
    return todo,out
def schedule(w,remaining,bundle,turn,cap):
    chosen={};roots=Counter()
    def register(q):
        k=rt(q)
        if k in chosen or w.u.lookup(q) or len(q)>=34 or defense.exclude(q) or w.tried[k]>=2:return
        chosen[k]=q
    if turn<=1:
        for a,qs in sorted(bundle.items(),key=lambda r:(len(r[1]),r[0])):
            p=a[:-1]
            if rt(p) in w.claims:continue
            for q in qs:
                if turn==0:register(q)
                else:
                    terms=w.solve(q)
                    if len(terms)<=7:
                        for term in terms:register(term)
            if len(chosen)>=min(cap,55):break
    if turn:
        freq=Counter(rt(q) for ts in remaining.values() for q in ts)
        def priority(p):
            i,depth,prefix,s,g,m=w.rank[rt(p)]
            cost=sum((1+1.9*w.tried[rt(q)])/freq[rt(q)] for q in remaining[p])
            return (cost/(1+1.4*s+.6*g/m+.3*(depth>=10)+.3*(i>=4)),-s,depth,i,p)
        queue=sorted(remaining,key=priority)
        for group,limit in ((0,len(chosen)+max(14,(cap-len(chosen))//3)),(1,cap),(2,cap)):
            for p in queue:
                i=w.rank[rt(p)][0]
                if group!=2 and group!=int(i>=4):continue
                qs=remaining[p]
                if any(w.tried[rt(t)]>=2 or len(t)>=34 or defense.exclude(t) for t in qs):continue
                add={rt(t):t for t in qs if rt(t) not in chosen and not w.u.lookup(t)}
                if not add or len(chosen)+len(add)>limit:continue
                roots['late' if i>=4 else 'early']+=1
                for t in add.values():register(t)
    print('PICK',turn,len(chosen),roots,flush=True)
    return list(chosen.values())
def run(f,w,attempts):
    w.solve=types.MethodType(prune,w);w.filtered=set();w.tried.clear()
    candidates=borrowable(w);proven=[];labels=[];summary=[]
    plan=[(11,60),(6,102),(6,104),(7,108),(7,108),(8,100),(9,96),(9,96)]
    print('SHORT',len(candidates),flush=True)
    for i in range(len(plan)+1):
        locked60()
        remaining,promoted=explore(w,candidates)
        proven+=promoted
        pending=w.examine()
        name='patch-issued'+str(i);repair51.receipt(w.claims,name)
        print('STEP',i,len(w.claims),sum(w.rank[k][0]>=4 for k in w.claims),len(pending),sum(map(len,pending.values())),len(proven),w.errors,flush=True)
        record=dict(base=HASH59,profile=ident8(),inputs=list(labels),labels=[name],summary=summary,via=proven,
                todo={p.hex():[q.hex() for q in ts] for p,ts in pending.items()})
        atomic(HOME60/'patch.json',record)
        atomic(HOME60/('repair-'+str(i)+'.json'),dict(remaining={a.hex():[q.hex() for q in qs] for a,qs in remaining.items()},completed=proven))
        if not pending or i==len(plan):break
        sec,cap=plan[i];tasks=schedule(w,pending,remaining,i,cap)
        if not tasks:break
        tag='patch-work'+str(i);root=HOME60/tag
        if not (root/'summary.json').exists():
            solve50.Adaptive=Focus
            work(f,str(root),tasks,{},sec,450,12)
        require(read(root/'plan.json')['tasks']==[q.hex() for q in tasks],'changed')
        w.ingest(str(root));labels.append(tag);w.filtered.clear()
        c=Counter()
        for x in pack(str(root)):
            z=x['counts'];c.update(tasks=1,solved=int(x['closed']),picks=z.get('strong_pick',0),sibling=z.get('root_sibling',0),
                tape=z.get('tape_offer',0),forces=z.get('forced_defense',0),cuts=z.get('discarded_line',0))
        summary.append(dict(c));print('HINTS',tag,c,flush=True)
    locked60();require(not (HOME60/'joint.json').exists(),'already sealed')
    repair51.receipt(w.claims,'joint-issued');record['labels']=['joint-issued'];atomic(HOME60/'joint.json',record)
    print('END PATCH',len(w.claims),flush=True)

