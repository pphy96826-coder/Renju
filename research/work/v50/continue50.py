"""Bounded rounds with per-board retry history. A deadline carries no proof information."""
from many50 import *
def schedule(doc,labels,sec,ms,cap):
    old=defaultdict(list)
    for s in labels:
        plan=read(U/s/'plan.json')
        for h in plan['tasks']:old[rt(bytes.fromhex(h))].append((plan['secs'],plan['ms']))
    price=Counter();tasks={};skips=Counter()
    for h,qs in doc['todo'].items():price[h[:8]]+=len(qs)
    for h,qs in sorted(doc['todo'].items(),key=lambda a:(price[a[0][:8]],len(a[1]),a[0])):
        for q in sorted(map(bytes.fromhex,qs),key=lambda q:(len(q),q)):
            k=rt(q)
            if len(q)>=34:skips['horizon']+=1;continue
            if any(s>=sec and t>=ms for s,t in old[k]):skips['dominated']+=1;continue
            if len(old[k])>=3:skips['stalled']+=1;continue
            if k in tasks:skips['duplicate']+=1;continue
            tasks[k]=q
    print('SCHEDULE',len(tasks),dict(skips),sec,ms,flush=True)
    return list(tasks.values())[:cap]
def advance(groups,label,start,budgets):
    prefer();f=faster();pairs=chosen(groups);labels=[label+'-work'+str(j) for j in range(start)]
    for j in range(start,start+len(budgets)+1):
        checks();folder=label+'-stage'+str(j)
        doc=stage(f,pairs,labels,folder)
        require(doc['labels']==labels and doc['profile']==ident8(),'bad checkpoint')
        if not doc['todo'] or j==start+len(budgets):break
        sec,ms,cap=budgets[j-start];jobs=schedule(doc,labels,sec,ms,cap)
        if not jobs:break
        target=label+'-work'+str(j)
        if not (U/target/'summary.json').exists():
            # Rehydrate on restart so that a solved subgraph is not recomputed.
            if j==start:consume(f,labels)
            work(f,target,jobs,{},sec,ms,14)
        require(read(U/target/'summary.json')['complete'],'incomplete')
        labels.append(target)
    print('END',label,j,flush=True)
if __name__=='__main__':advance(CLS,'ladder',4,[(14,2400,98),(16,3000,98),(20,3800,84)])
