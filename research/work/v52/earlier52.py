"""Retry only sibling groups that can presently finish an early parent."""
from ladder52 import *
def run():
    f=search52()
    old=read(HOME52/'test/delta.json')
    require(old['previous']==BASE and not old['attached'] and not old['alternatives'],'unexpected base')
    apply(f,[str(HOME52/s) for s in old['labels']])
    require(report8(f)['rows']==read(HOME52/'test/pressure.json')['rows'],'incorrect pressure')
    groups=[d for d in impacts(f) if d['gain'] and (d['depth']==8 or d['depth']==6 and len(d['paths'])<=2)]
    groups.sort(key=lambda d:(-d['gain']/len(d['paths']),d['prefix'],d['paths']))
    cover_actual(f);grow(f);guide50.library=Rich(f.trees)
    labels=[];counts=Counter()
    for i in range(max(len(g['paths']) for g in groups)):
        guard52()
        jobs=[bytes.fromhex(g['paths'][i]) for g in groups if len(g['paths'])>i]
        jobs=[p for p in jobs if rt(p) not in f.trees]
        if not jobs:continue
        name='prefix-'+str(i);counts.update(runbatch(f,str(HOME52/name),jobs,16 if not i else 13,2600 if not i else 2000,9,True))
        labels.append(name);done=[s for g in groups for s in g['paths'] if rt(bytes.fromhex(s)) in f.trees]
        atomic(HOME52/'prefix.json',dict(profile=ident8(),base=BASE,labels=labels,counts=counts,closed=done,groups=groups))
        print('PROGRESS',len(done),len(jobs),flush=True)
    print('END PREFIX',len(labels),len(done),flush=True)
if __name__=='__main__':run()

