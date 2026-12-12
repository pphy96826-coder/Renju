"""Scan unresolved paths from the top, then repair the real width-eight search."""
from adapter70 import *
def initial_paths():
    return [bytes.fromhex(r) for more in read(D70/'verified.json')['pending'].values() for r in more]

def jobs70(f,src,qs,name,sec):
    dest=D70/name
    if (dest/'plan.json').exists():
        qs=list(map(bytes.fromhex,read(dest/'plan.json')['tasks']))
    stats=dispatch70(f,name,qs,sec,min(len(qs),10))
    absorb(f,src,dest)
    return stats

def sweep(f,src,main,folder):
    with local70() as u:
        s=Solver(f,u,src)
        left={p.hex():[q.hex() for q in s.expand(p).values()] for p,_,_ in main}
        f.trees.update(u.memo)
    print('GAPS',[(p,len(terms),terms[:1]) for p,terms in left.items() if terms],flush=True)
    atomic(D70/(folder+'.json'),dict(left=left))
    return left

def run():
    f,src,prior,t,main,deep=recover()
    selected=[];trace=[]
    with local70() as u:
        for line in initial_paths():
            earliest=None
            for j in range(6,len(line)+1,2):
                p=line[:j]
                require(reachable8(p,u.r,u.pins),'prefix illegal')
                require(p[-1] in u.rank8(p[:-2],p[-2]),'inactive prefix')
                if u.lookup(p):continue
                a=mate.solve(p,mode=3 if j>=28 else 2,budget=100000)
                trace.append(a)
                if a['status']=='WIN' and not earliest:earliest=p
                print('PATH',seq(p),a['status'],a.get('d'),a.get('b'),flush=True)
            selected.append(earliest or line)
    atomic(D70/'trace.json',trace)
    jobs70(f,src,selected,'branch',19)
    left=sweep(f,src,main,'after')
    for stepno in range(4):
        name='repairs'+str(stepno)
        todo={}
        for ps in left.values():
            for h in ps:
                q=bytes.fromhex(h)
                if q not in selected and rt(q) not in prior and not tactic.exclude(q) and len(q)<34:
                    todo.setdefault(rt(q),q)
        if (D70/name/'plan.json').exists():qs=list(map(bytes.fromhex,read(D70/name/'plan.json')['tasks']))
        else:qs=list(todo.values())[:28]
        if not qs:break
        jobs70(f,src,qs,name,12);prior.update(map(rt,qs))
        left=sweep(f,src,main,'after'+str(stepno))
    verify70(f,src,D70/'rerun')
if __name__=='__main__':run()
