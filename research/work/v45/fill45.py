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
    if un and len(un)<=8:
        for w in list(un):
            if time.monotonic()>=s.dead:break
            c=a+bytes([w])
            y=s.expand(c,min(s.dead,time.monotonic()+10))
            if y:
                sub[str(w)]=y;un.remove(w);stats['extra_closed']+=1
                print('EXTRA',seq(c),flush=True)
    if len(sub)!=len(missing) and len(q)>=14 and time.monotonic()<s.dead:
        t=s.expand(q,min(s.dead,time.monotonic()+9))
        if t:
            print('ALTERNATE',seq(q),flush=True)
            stats['replaced']+=1;done[k]=t;return t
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
if __name__=='__main__':
    w=moves(sys.argv[1])[0];folder=SHELF/('fill-'+co(w));folder.mkdir(exist_ok=False)
    g=read(A/'ladder.json')['proofs'][0]['graph']['nodes']
    C.init();done={};stats=collections.Counter();issues=[]
    try:
        require(w in domain(C.judge) and not exists(w),'origin')
        with tempfile.TemporaryDirectory(dir=A) as td:
            e=RecoveryNative(Path(td)/'fill.tape')
            try:
                e.e.game_ply_cap=35
                s=ParentSolve(e,w,180)
                s.good=done
                t=walk(PRE+bytes([w]),g[0]['white'][str(w)])
            finally:e.close()
        n=commit(w,t,'rank lift with extra replies') if t and not exists(w) else 0
        atomic(folder/(co(w)+'.json'),dict(w=w,stats=dict(stats),nodes=n,issues=issues,work=dict(s.stat)))
        print('LIFT',co(w),dict(stats),n,flush=True)
    finally:C.judge.close()
