"""Look for attacks on the actual White-6 frontier. Score is a scheduling hint, never a verdict."""
from base53 import *
from pilot50 import options,pick,step
from and50 import Waves
import repair51
def describe(f):
    groups=[g for g in impacts(f) if g['depth']==6]
    groups.sort(key=lambda g:(-g['gain']/len(g['paths']),-g['links'],g['prefix'],g['paths']))
    tasks=[bytes.fromhex(g['paths'][i]) for i in range(8) for g in groups if i<len(g['paths'])]
    require(len(tasks)==291,'frontier')
    dest=HOME53/'six.json'
    if not dest.exists():
        with mp.get_context('fork').Pool(8,maxtasksperchild=8) as pool:
            rows=[]
            for item in pool.imap(options,[(q,None,1750) for q in tasks],chunksize=1):
                rows.append(item)
                if len(rows)%35==0:print('PROGRESS',len(rows),flush=True)
        atomic(dest,dict(profile=ident8(),base=HASH52,rows=rows))
    rows=read(dest)['rows'];supplements(f)
    require([x['p'] for x in rows]==[q.hex() for q in tasks],'order')
    candidates={};favored=[]
    for x in rows:
        if not x['options']:continue
        p=bytes.fromhex(x['p']);d=pick(x)
        if d['estimate']<=29 or len(d['miss'])==0 or (len(d['miss'])<=1 and d['estimate']<200):
            candidates[p]=x['options']
            favored.append((d['estimate'],len(d['miss']),p,d['b']))
    print('FAVOR',len(favored),Counter((int(v<=29),k) for v,k,_,_ in favored),flush=True)
    for v,k,p,b in sorted(favored)[:16]:print('M6',seq(p),co(b),round(v,3),k,flush=True)
    return candidates
def combine(f,targets,labels,credits):
    with tempfile.TemporaryDirectory(dir=HOME53) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Waves(f,u,[name53(n) for n in labels]);todo={}
            for p,opts in targets.items():
                k=rt(p)
                if k in credits:continue
                for x in opts:
                    a=p+bytes([x['b']]);require(x['ws']==f.rank[rt(a)][:8],'frozen reply drift')
                    w.actions[k][x['b']]=dict(a=a,v=x['estimate'],ws=x['ws'])
                pending=w.expand(p,1)
                if not pending:
                    z=u.lookup(p);credits[k]=u.issue(p,z);f.trees[k]=z
                    print('JOIN',seq(p),credits[k]['nodes'],flush=True)
                else:todo[p.hex()]=[q.hex() for q in pending if len(q)<34]
            return todo
        finally:u.close()
def run():
    f=warm53();candidates=describe(f)
    repair51.HOME51=HOME53;claims={};labels=[]
    for i in range(6):
        guard53();todo=combine(f,candidates,labels,claims)
        print('PASS',i,len(todo),sum(map(len,todo.values())),len(claims),flush=True)
        name='six-issued'+str(i);repair51.receipt(claims,name)
        atomic(HOME53/'six-progress.json',dict(base=HASH52,profile=ident8(),todo=todo,labels=labels+[name]))
        if i==5:break
        sec,ms,cap=[(10,1600,72),(11,1900,68),(13,2300,64),(14,2750,61),(16,3300,54)][i]
        tasks=schedule(dict(todo=todo),[name53(n) for n in labels],sec,ms,cap)
        if not tasks:break
        label='six-work'+str(i)
        batch(f,label,tasks,sec,ms,9);labels.append(label)
    print('END SIX',len(claims),flush=True)
if __name__=='__main__':run()

