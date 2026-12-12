"""Use a width-4 witness solely to propose moves. At each node ask the full referee
domain, check all extra moves, and never accept an uncovered or timed-out child."""
from enter45 import *
def walk(q,i):
    require(running(),'STOP')
    node=g[i]
    if 'white' not in node:return node
    k=board(q)
    if k in done:return done[k]
    b=node['black'];a=q+bytes([b]);pin=C.pins.get(k)
    require(not pin or b==pin[0],'pin')
    require(V.in_area(b,q) and set(check_action(C.judge,q,b))==set(range(226))-set(a),'black or replies')
    ws=node['white']
    lines=[g[j]['vcf'] for j in ws.values() if 'vcf' in g[j]]+[[m] for m in fives(a)]
    z=rescue.rescue(C.cover(dict(path=a.hex(),order=[],lines=lines)))
    missing=list(points(int(z['missing'],16)));sub={};un=[]
    for w in missing:
        x=ws.get(str(w))
        if x is None:
            un.append(w);continue
        u=walk(a+bytes([w]),x)
        if u:sub[str(w)]=u
    stats['candidates']+=1
    if un:
        issues.append(dict(path=seq(a),count=len(un),extra=list(map(co,un))))
        stats['unranked']+=len(un)
    if len(sub)!=len(missing):
        if len(a)==11:
            for w,t in sub.items():
                child=a+bytes([int(w)])
                n=cl.verify(compile_doc(child,t),True)
                raw=pack(t,folder/(co(q[-1])+'-'+co(int(w))+'.json.gz'))
                print('INNER',seq(child),n,raw[:12],flush=True)
        return
    t=dict(black=b,groups=z['hits'],subs=sub)
    done[k]=t;stats['closed']+=1
    return t
def work(w):
    global done,stats,issues
    C.init();done={};stats=collections.Counter();issues=[]
    try:
        require(w in domain(C.judge),'origin')
        t=walk(PRE+bytes([w]),g[0]['white'][str(w)])
        n=commit(w,t,'rank lift') if t and not exists(w) else 0
        atomic(folder/(co(w)+'.json'),dict(w=w,stats=dict(stats),nodes=n,issues=issues))
        print('LIFT',co(w),dict(stats),n,flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    folder=SHELF/'lift';folder.mkdir(exist_ok=False)
    g=read(A/'ladder.json')['proofs'][0]['graph']['nodes']
    with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:pool.map(work,moves('G8 H7 I8'),chunksize=1)
    print('DONE')
