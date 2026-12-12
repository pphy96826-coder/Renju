"""Concentrate on the two remaining H11 White-4 strategies. Retain the original Black-5 choices."""
from roots53 import *
def run():
    f=warm53();targets={}
    allowed=[moves(q) for q in ('H8 H11 H6 G10 F6','H8 H11 H6 G11 G7')]
    for row in read(HOME53/'six.json')['rows']:
        p=bytes.fromhex(row['p'])
        if p[:5] in allowed:targets[p]=row['options']
    require(len(targets)==16 and all(x for x in targets.values()),'incomplete group')
    repair51.HOME51=HOME53
    previous=[];claims={};labels=[]
    for i in range(6):
        guard53()
        # Read only sealed batches. Never insert a result from a still-running task.
        for s in ['quick']+['six-work'+str(j) for j in range(5)]:
            path=HOME53/s/'summary.json'
            if s not in previous and path.is_file() and read(path)['complete']:previous.append(s)
        todo=combine(f,targets,previous+labels,claims)
        name='anchor-issued'+str(i);repair51.receipt(claims,name)
        atomic(HOME53/'anchor.json',dict(profile=ident8(),base=HASH52,todo=todo,ingested=previous,labels=labels+[name]))
        print('PASS',i,len(claims),[(seq(bytes.fromhex(h)[3::2]),len(x)) for h,x in todo.items()],flush=True)
        if not todo or i==5:break
        sec,ms,cap=[(11,1850,44),(12,2180,48),(13,2500,52),(15,2900,48),(17,3450,42)][i]
        used={rt(bytes.fromhex(h)) for s in (HOME53.glob('six-work*/plan.json')) for h in read(s)['tasks']}
        used.update(rt(bytes.fromhex(h)) for s in labels for h in read(HOME53/s/'plan.json')['tasks'])
        tasks={}
        for h,sub in sorted(todo.items(),key=lambda t:(len(t[1]),t[0])):
            for src in sub:
                p=bytes.fromhex(src);k=rt(p)
                if k not in used:tasks.setdefault(k,p)
        if not tasks:break
        label='anchor-work'+str(i);batch(f,label,list(tasks.values())[:cap],sec,ms,7);labels.append(label)
    print('END ANCHOR',len(claims),flush=True)
if __name__=='__main__':run()

