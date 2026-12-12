"""Rebuild one deep continuation from exact registered ranks, with explicit verified sibling joins."""
from deep8 import *
import deep8
import repair8
PATH=moves('H8 G11 I9 G9 G7 J10 F8 G12 G10 H9 E8 G8 F6 E5 D7 F9 F7 H7 E7 C7 F4 F5')
def restore2():
    f=restored()
    deep8.existing=set(map(rt,f.frontier()))
    attach8(f,['pairs']);internal(f,['probe','sweep','pairs']);f.propagate()
    require(report8(f)['rows']==read(J8/'fold2/pressure.json')['rows'],'inconsistent fold2')
    return f
def window(f,lines,labels):
    repair8.forest=f;repair8.profile=bytes.fromhex(ident8())
    if labels:
        supplements(f);attach8(f,labels);internal(f,labels)
    options={};todo={};ledger=[]
    with tempfile.TemporaryDirectory(dir=J8) as td:
        u=Local8(td)
        try:
            u.counts=Counter()
            for path in lines:
                for i in range(6,len(path),2):
                    p=path[:i];a=path[:i+1];b=path[i]
                    ws=f.rank.get(rt(a),[])
                    require(len(ws)==8 and path[i+1] in ws,'prior '+seq(a))
                    options[a]=ws
            for a in sorted(options,key=lambda a:-len(a)):
                p=a[:-1];b=a[-1]
                if u.lookup(p):continue
                ws=options[a];kids={};miss=[]
                for w in ws:
                    q=a+bytes([w]);t=u.direct(q)
                    if t:kids[w]=t
                    else:miss.append(w)
                if not miss:
                    t=('g',b,tuple(ws),kids)
                    row=u.issue(p,t)
                    ledger.append(dict(path=p.hex(),closed=True,proofs=[row],gaps=[],counts={},seconds=0))
                    f.trees[rt(p)]=t
                    print('JOIN',seq(p),row['nodes'],flush=True)
                else:
                    for w in miss:
                        q=a+bytes([w])
                        if not any(rt(x[:-1])==rt(q) for x in options):todo[rt(q)]=q
                    print('OPEN',seq(a),seq(miss),flush=True)
        finally:u.close()
    paths=list(todo.values())
    return paths,ledger
def first():
    f=restore2()
    todo,records=window(f,[PATH],[])
    atomic(J8/'trunk-plan.json',dict(paths=[q.hex() for q in todo],joined=records))
    print('TARGETS',len(todo),flush=True)
    if todo:work8(f,todo,'trunk',14,25,780,1)
if __name__=='__main__':first()
