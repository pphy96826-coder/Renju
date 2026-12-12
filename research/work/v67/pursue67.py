"""Prioritize complete alternative AND subtrees; replay all positive receipts on a fresh load."""
from snapshot67 import *
def choosejobs(w,rows,cap):
    priorities={};budget=Counter();best={}
    for p,b,groups in rows:
        if not groups:continue
        children={}
        for _,qs in groups:
            for q in qs:children[rt(q)]=q
        weighted=sum(1+2.4*w.visits[k]+(200 if len(q)>=34 or tactic.exclude(q) else 0) for k,q in children.items())
        best[p]=min(weighted,best.get(p,1e9))
        for p6,qs in groups:
            price=sum(1+2.4*w.visits[rt(t)]+(200 if len(t)>=34 or tactic.exclude(t) else 0) for t in qs)
            value=(price+.4*weighted)*(.10 if p[1]==97 else 1)
            if len(groups)==1:value*=.48
            k=rt(p6)
            if k not in priorities or priorities[k][0]>value:priorities[k]=(value,p6,qs)
            for t in qs:budget[rt(t)]+=1
    tasks={};sel=[]
    for value,p6,qs in sorted(priorities.values()):
        filtered=[q for q in qs if not w.u.lookup(q) and not tactic.exclude(q) and len(q)<34 and w.visits[rt(q)]<3]
        if not filtered:continue
        filtered.sort(key=lambda q:(w.visits[rt(q)],-budget[rt(q)],-len(q),q))
        new=[]
        for t in filtered:
            if len(tasks)>=cap:break
            if rt(t) not in tasks:tasks[rt(t)]=t;new.append(t.hex())
        if new:sel.append([p6.hex(),new])
        if len(tasks)>=cap:break
    print('OUTSTANDING',[(seq(p),round(v,2)) for p,v in best.items()],len(tasks),len(sel),flush=True)
    return list(tasks.values()),sel
def run():
    f=begin()
    for _ in range(150):
        if (D67/'progress1.json').exists():break
        guard();time.sleep(1)
    labels=read(D67/'waves.json')['labels']
    require('pool1' in labels,'missing batch')
    labels=list(dict.fromkeys(['retry','safety','spread','breadth']+labels))
    src=restore(f,labels)
    start,stop=map(int,sys.argv[1:])
    if start>2:
        labels+=['pool'+str(j) for j in range(2,start)]
        src=restore(f,labels)
    for j in range(start,stop):
        name='pool'+str(j)
        with engine() as u:
            w=Solver(f,u,src);w.load(labels)
            rows=w.inspect();paths,picks=choosejobs(w,rows,92)
            atomic(D67/(name+'-tree.json'),dict(rows=encode(rows),selected=picks))
        if not paths:break
        runbatch(f,name,paths,12,14)
        labels.append(name)
        new=actions(labels)
        for k,m in new.items():src[k].update(m)
        with engine() as u:Solver(f,u,src).inspect()
        details(f,'progress'+str(j))
        atomic(D67/'pursuit.json',dict(labels=labels))
        if (D67/'FINISH').exists():break
    print('END PURSUE',labels,flush=True)
if __name__=='__main__':run()
