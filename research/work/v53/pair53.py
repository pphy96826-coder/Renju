"""Join pending defensive deviations to an exact transformed plan on its own board."""
from exact53 import *
import repair51
def analyze(f,labels,targets,claims,iteration):
    todo={};reused=[];stored={}
    with tempfile.TemporaryDirectory(dir=HOME53) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Waves(f,u,labels)
            for h,hints in targets.items():
                p=bytes.fromhex(h);k=rt(p)
                if k in claims:continue
                b=hints[0]['mapped']
                if b not in w.actions.get(k,{}) and k not in f.trees:continue
                if b in w.actions[k]:w.actions[k]={b:w.actions[k][b]}
                pending=w.expand(p,1)
                if pending:
                    todo[h]=[q.hex() for q in pending]
                else:
                    z=u.lookup(p);claims[k]=u.issue(p,z);f.trees[k]=z
                    print('JOIN',seq(p),claims[k]['nodes'],flush=True)
        finally:u.close()
    return todo
def connect53():
    f=warm53();front=set(read(S52/'frontier.json')['paths'])
    plans=read(HOME53/'exact.json')['targets']
    targets={h:d for h,d in plans.items() if h in front}
    require(len(targets)==3,'matching subset drift')
    prev=[name53('replay')]
    for slug in ['center']:
        doc=read(HOME53/(slug+'.json'));prev+=doc['labels']
    claims={};labels=[];repair51.HOME51=HOME53
    for i in range(7):
        guard53();history=prev+[name53(x) for x in labels]
        todo=analyze(f,history,targets,claims,i)
        receipt='pair-issued'+str(i)
        repair51.receipt(claims,receipt)
        atomic(HOME53/'paired.json',dict(profile=ident8(),base=HASH52,seed=prev,targets=targets,todo=todo,labels=labels+[receipt]))
        print('PASS',i,len(claims),[(seq(bytes.fromhex(h)),len(qs)) for h,qs in todo.items()],flush=True)
        if i==6 or not todo:break
        sec,ms,cap=[(13,2410,58),(15,2830,56),(13,2500,54),(16,3300,50),(18,4000,42),(22,4600,32)][i]
        jobs=schedule(dict(todo=todo),history,sec,ms,cap)
        if not jobs:break
        name='pair-work'+str(i);batch(f,name,jobs,sec,ms,7);labels.append(name)
    print('END PAIRED',len(claims),flush=True)
if __name__=='__main__':connect53()

