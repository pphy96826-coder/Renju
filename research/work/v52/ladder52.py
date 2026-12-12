"""Resolve sibling attacks in rounds. Keep partial strategies isolated from sealed trees."""
from base52 import *
from branches51 import Rich,chosen,stage,schedule
from pilot50 import options
TARGETS=[('E11','G11'),('E11','F11'),('F10','E9'),('G11','E9'),('E11','D10')]
NORTH=[('H11',w) for w in ('G10','G11','F9','G12')]
def grow(f):
    seen=set()
    def walk(q,t):
        k=rt(q)
        if k in seen:return
        seen.add(k);f.trees.setdefault(k,t)
        if t[0]=='g':
            for w,z in t[3].items():walk(q+bytes([t[1],w]),z)
    for k in f.maximal:walk(f.paths[k],f.ready[k])
    for q,t in boundary(f).values():walk(q,t)
    print('ACTIVE',len(seen),len(f.trees),flush=True)
def fresh(f,slug,groups):
    file=HOME52/(slug+'-arms.json')
    if not file.exists():
        want=[]
        for g in groups:
            row=next(x for x in read(U/'ranked4.json') if tuple(map(co,bytes.fromhex(x['prefix'])[1:4:2]))==g)
            for w in row['miss']:want.append(bytes.fromhex(row['prefix'])+bytes([w]))
        with mp.get_context('fork').Pool(8) as pool:rows=pool.map(options,[(q,None,4400) for q in want])
        atomic(file,rows)
    supplements(f)
    rows=read(file)
    for x in rows:print(seq(bytes.fromhex(x['p'])),[(co(o['b']),o['estimate'],len(o['miss'])) for o in x['options']],flush=True)
    return [(bytes.fromhex(x['p']),x['options']) for x in rows]
def ladder(slug,rounds):
    f=search52();grow(f);guide50.library=Rich(f.trees)
    pairs=chosen(TARGETS) if slug=='south' else fresh(f,slug,NORTH)
    labels=[];base='../solver-v52/'+slug
    for j in range(rounds+1):
        guard52();doc=stage(f,pairs,labels,base+'-stage'+str(j))
        require(doc['labels']==labels and doc['profile']==ident8(),'wrong history')
        if not doc['todo'] or j==rounds:break
        sec,ms,limit=[(10,1650,90),(13,2450,104),(11,2000,105),(12,2250,100),(14,2700,85),(15,3000,75),(18,3750,64),(20,4250,54),(22,4700,50)][min(j,8)]
        jobs=schedule(doc,labels,sec,ms,limit)
        if not jobs:break
        name=slug+'-work'+str(j)
        runbatch(f,str(HOME52/name),jobs,sec,ms,10,True)
        labels.append(base+'-work'+str(j))
    print('END',slug,j,flush=True)
if __name__=='__main__':ladder(sys.argv[1],int(sys.argv[2]))

