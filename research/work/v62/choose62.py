"""Allocate workers to unresolved descendants; never assume matches across the two opening histories."""
from engine62 import *
import math
def needed(w):
    w.cache={}
    report={}
    for q in targets62():
        tail=w.solve(q)
        report[q.hex()]={'pending':[v.hex() for v in tail],'done':not bool(tail)}
    for q in parents():
        d=step(w.u,q,141)
        require(d and not d.get('terminal'),'different G6')
        if not d['miss']:
            a=q+bytes([141])
            w.u.memo[rt(q)]=('g',141,tuple(d['ws']),{v:w.u.lookup(a+bytes([v])) for v in d['ws']})
        report[q.hex()]=dict(white=d['ws'],miss=d['miss'])
    return report
def priority(w,rem):
    freq=Counter(rt(q) for ts in rem.values() for q in ts)
    def cost(p):
        i,depth,prefix,single,gain,size=w.rank[rt(p)]
        ts=rem[p]
        price=sum((1+min(6,w.tried[rt(q)]*3+w.previous[rt(q)]))*(.78 if len(q)>=18 else 1)/freq[rt(q)] for q in ts)
        return price/(1+1.1*single+.33*gain/size+.26*(i>=4)+.25*(depth>=10)),-single,-depth,i,p
    return sorted(rem,key=cost)
def schedule(w,rem,pair,i,cap):
    taken={};usage=Counter();trees=Counter()
    def eligible(p):
        k=rt(p)
        return k not in taken and not w.u.lookup(p) and len(p)<34 and not defense.exclude(p) and not w.tried[k] and not w.previous[k]
    def add(path,kind):
        if eligible(path) and len(taken)<cap:
            taken[rt(path)]=path;usage[kind]+=1
    # Carry an exact earlier sibling forward, and test the remaining replies individually.
    for q in targets62():
        for h in pair[q.hex()]['pending']:
            t=bytes.fromhex(h)
            if usage['E5']>=min(cap//3,28):break
            add(t,'E5')
    if i<3:
        for row in read(HOME61/'priorities.json')['rows']:
            if usage['donor']>=16:break
            p=bytes.fromhex(row['p'])
            if p not in rem:continue
            d=next((o for o in row['options'] if o['donor']),None)
            b=next((o for o in row['options'] if o['baseline']),None)
            if not d or len(d['miss'])>2 or (b and len(d['miss'])>=len(b['miss'])):continue
            for v in d['miss']:
                ts=w.solve(p+bytes([d['b'],v]))
                if len(ts)<=10:
                    for t in ts:add(t,'donor')
    ordered=priority(w,rem)
    for p in ordered:
        ts=rem[p];ix=w.rank[rt(p)][0]
        if any(rt(q) not in taken and not eligible(q) for q in ts):continue
        if len([q for q in ts if rt(q) not in taken])+len(taken)>cap:continue
        kind='late' if ix>=4 else 'early'
        for q in ts:add(q,kind)
        trees[kind]+=1
    if len(taken)<cap:
        for p in ordered:
            for q in rem[p]:add(q,'partial')
    print('PICK',i,len(taken),usage,trees,flush=True)
    return list(taken.values())
def exposed(w,pair):
    # Attach a complete E5 route only after rechecking the seven other replies to F6.
    for q in parents():
        p=q[:-2]
        if w.u.lookup(p) or not w.u.lookup(q):continue
        d=step(w.u,p,q[-2]);a=q[:-1]
        if d and not d.get('terminal') and not d['miss']:
            w.u.memo[rt(p)]=('g',a[-1],tuple(d['ws']),{v:w.u.lookup(a+bytes([v])) for v in d['ws']})
def search(w):
    labels=[];stats=[];seen=set()
    def load(name):
        folder=HOME62/name
        w.ingest(str(folder));labels.append(name);stats.append(summaries(folder))
        w.filtered.clear();w.cache={}
    load('pair-0')
    plan=[(6,84),(6,108),(7,104),(7,100),(8,100),(8,96),(9,88),(9,84)]
    for i in range(len(plan)+1):
        locked62()
        pair=needed(w);exposed(w,pair);todo=refresh(w)
        record=dict(base=HASH61,profile=ident8(),labels=['joint-issued'],inputs=labels,summary=stats,todo=pack_todo(todo))
        print('FRONT',i,len(w.claims),len(todo),sum(map(len,todo.values())),sum(bool(v.get('done')) for v in pair.values()),w.errors,flush=True)
        repair51.receipt(w.claims,'round-'+str(i))
        atomic(HOME62/('progress-'+str(i)+'.json'),dict(**record,pair=pair))
        if i==len(plan) or not todo or (HOME62/'DRAIN').exists():break
        sec,cap=plan[i];name='wave-'+str(i);root=HOME62/name
        tasks=schedule(w,todo,pair,i,cap)
        if (root/'plan.json').exists():
            prior=[bytes.fromhex(q) for q in read(root/'plan.json')['tasks']]
            require(set(map(rt,tasks))==set(map(rt,prior)),'schedule changed');tasks=prior
        if not tasks:break
        require(not set(map(rt,tasks))&seen,'duplicate');seen.update(map(rt,tasks))
        if not (root/'summary.json').exists():
            solve50.Adaptive=Focus
            work(w.f,str(root),tasks,{},sec,450,12)
        load(name)
    require(not (HOME62/'joint.json').exists(),'already completed')
    repair51.receipt(w.claims,'joint-issued');atomic(HOME62/'joint.json',record)
    print('END SEARCH',len(w.claims),len(labels),flush=True)
