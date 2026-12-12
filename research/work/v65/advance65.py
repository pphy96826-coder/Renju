"""Combine move orders after each pass; arm one early redirect per opening action and keep independent proof jobs alive."""
from front65 import *
HASH64='49b469e60c6a8f1bb8befbafb2111c2e1877b235a09742576ea1c4f06b9bc26a'
def guard65():
    locked64()
    require(live65() and read(HOME64/'current.json')==read(HOME64/'sealed-result.json') and sha((S64/'delta.json').read_bytes()).hex()==HASH64==read(HOME64/'current.json')['sha256'],'candidate drift')
    require(__import__('shutil').disk_usage(HOME65).free>3*1024**3,'headroom')
redirects=set()
class Rescue(EarlyBlack):
    def tryaction(self,p,b,v):
        if len(p)>8 and (rt(p[:8]),p[8]) in redirects:
            # Already dispatched. Preserve the counter filter without interrupting every sibling on that same action.
            return DeepBlack.tryaction(self,p,b,v)
        return super().tryaction(p,b,v)
def extend(w):
    rows=read(HOME65/'first.json')
    for r in rows:
        p=bytes.fromhex(r['p'])
        for x in r['options']:
            if 'ws' in x:
                require(offer(w,p+bytes([x['move']]),x['ws'],x['miss'],score(x)),'lost probe')
    # Add options from adjacent strong defenses. Each is rechecked on this exact board.
    import collections
    todo=collections.defaultdict(list)
    for p,opts in [(BB+bytes([83,82]),[66,67,68]),(BB+bytes([70,56]),[99,83]),(AA+bytes([70,56]),[96,66])]:
        for b in opts:
            d=step(w.u,p,b)
            if d and not d.get('terminal'):todo[p].append((b,d))
    supplements(w.f)
    for p,opts in todo.items():
        for b,d in opts:require(offer(w,p+bytes([b]),d['ws'],d['miss'],30),'offer')
    atomic(HOME65/'donors.json',{p.hex():opts for p,opts in todo.items()})
def trans(w):
    tracks=[(BB,70,56,99,124),(BB,70,56,83,82),(AA,70,56,96,113)]
    data=[]
    for p,b,x,c,y in tracks:
        a=p+bytes([b,x,c,y]);z=p+bytes([c,y,b,x]);require(rt(a)==rt(z),'different')
        links=[]
        for q in (a,z):
            rows=[]
            for i in (9,11):
                ws=w.u.rank8(q[:i-1],q[i-1])
                rows.append([q[i],ws,ws.index(q[i])+1 if q[i] in ws else None])
            links.append(dict(path=q.hex(),orders=rows))
        t=w.u.lookup(a);data.append(dict(links=links,available=all(v[-1] for s in links for v in s['orders']),solved=bool(t)))
    return data
def select65(w,todo,rows,j,cap):
    tasks={};usage=Counter();multi=Counter()
    def add(t,label):
        k=rt(t);multi[k]+=1
        if len(tasks)>=cap or len(t)>=34 or w.u.lookup(t) or w.tried[k] or defense.exclude(t):return
        if k not in tasks:tasks[k]=t;usage[label]+=1
    # First pass covers both K11 and I10 orders and has room for short joins.
    def cluster(r):
        terms=[bytes.fromhex(h) for v in r['tasks'].values() for h in v]
        return sorted(terms,key=lambda q:(w.tried[rt(q)],-len(q),q))
    if j==1:
        q=BB+bytes([70,56,99,124])
        d=step(w.u,q,127)
        if d:
            for v in d['miss']:add(q+bytes([127,v]),'E7')
    order=sorted(todo,key=lambda p:(len(todo[p])/(1+.6*w.rank[rt(p)][3]+.35*(w.rank[rt(p)][0]>=4)),p))
    for p in order:
        if len(todo[p])>6 or usage['small']>=18:continue
        for t in todo[p]:add(t,'small')
    if j==1:
        for r in rows[:3]:
            for t in cluster(r):add(t,'exchange')
    else:
        for r in sorted(rows,key=lambda z:sum(len(t) for t in z['tasks'].values())):
            if not r['miss'] or w.u.lookup(bytes.fromhex(r['p'])):continue
            if usage['exchange']>=cap*.55:break
            for t in cluster(r):
                if usage['exchange']>=cap*.62:break
                add(t,'exchange')
    for p in order:
        ts=todo[p]
        if any(len(t)>=34 for t in ts) or len(tasks)+sum(rt(t) not in tasks and not w.tried[rt(t)] for t in ts)>cap:continue
        for t in ts:add(t,'ordinary')
    print('PICK',j,len(tasks),usage,'avoided',sum(k in tasks and v>1 for k,v in multi.items()),flush=True)
    return list(tasks.values())
def run():
    guard65();f=prepare65()
    with tempfile.TemporaryDirectory(dir=HOME65) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=collect65(f,u);extend(w);stats=[];summary=[];labels=[]
            for j,(sec,cap) in enumerate([(12,61),(10,96),(11,84),(12,84),(13,84)]):
                guard65();label='paired'+str(j);folder=HOME65/label
                if not (folder/'summary.json').exists():
                    if (folder/'plan.json').exists():tasks=[bytes.fromhex(h) for h in read(folder/'plan.json')['tasks']]
                    else:tasks=select65(w,todo,rows,j,cap)
                    if not tasks:break
                    solve50.Adaptive=Rescue;work(f,str(folder),tasks,{},sec,1200,12)
                w.ingest(str(folder));labels.append(label);summary.append(summaries(folder))
                counts=Counter()
                for x in pack(str(folder)):
                    event=x.get('redirect')
                    if not event:continue
                    e=event['event']
                    if e and 'p' in e:
                        redirects.add((rt(bytes.fromhex(e['p'])),e['exclude'][0]))
                        counts['low' if e['low'] else 'drop' if e['drop'] else 'tactical']+=1
                w.filtered.clear();w.cache={}
                rows=focus(w);todo=refresh(w);paths=trans(w)
                stats.append(dict(label=label,solved=len(w.claims),leaves=sum(map(len,todo.values())),redirects=dict(counts),links=paths,focus=rows))
                print('PASSED',j,len(w.claims),len(todo),stats[-1]['leaves'],counts,flush=True)
                repair51.receipt(w.claims,'issued'+str(j))
                atomic(HOME65/'plan65.json',dict(base=HASH64,stats=stats,todo=pack_todo(todo)))
                if not todo or (HOME65/'FINISH').exists():break
            guard65();require(not (HOME65/'joint.json').exists(),'already complete')
            repair51.receipt(w.claims,'joint-issued')
            atomic(HOME65/'joint.json',dict(base=HASH64,profile=ident8(),inputs=labels,labels=['joint-issued'],summary=summary,todo=pack_todo(todo)))
            print('END ADVANCE',len(w.claims),flush=True)
        finally:u.close()
if __name__=='__main__':run()
