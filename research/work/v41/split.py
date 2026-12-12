"""Independent, bounded site searches. Never mutate the live ranks, logs or progress files."""
from control import *
import finish as advance
from source_h8_width_adaptive_v26 import RAW
FORKS={k:p.split() for k,p in {
        '7061':'H8 H9 I9 G7 J10 I8 J7 J9 K10 I10 K8 K9 L9',
        '7060':'H8 G9 G7 I9 F7 F9 H9 G8 H6',
        '7052':'H8 H10 G7 I9 H6 J8 K7',
        '7051':'H8 G10 H7 H9 I8 G8 F7'}.items()}
def required(V,g):
    ranks={};seen=set()
    def walk(i,p):
        if i in seen:return
        seen.add(i)
        z=g['nodes'][i]
        if 'white' not in z:return
        a=p+bytes([z['black']]);key=V.board(a).hex()
        require(key not in ranks or ranks[key]==z['order'],'rank split')
        ranks[key]=z['order']
        for w,j in z['white'].items():walk(j,a+bytes([int(w)]))
    walk(0,bytes(g['path']))
    return ranks

def focus(h,seconds):
    require(scoped_room(),'STOP')
    main=V.RUN
    root=bytes.fromhex(h)
    live=read(main/(h+'-progress.json'))
    require(live['width']==4 and live['max_ply']==35 and live['policy']==V.POLICY,'policy')
    N.Native=RecoveryNative
    cls=advance.adapt(V,TX.make_search(V,V.Search,TX.load_index(V)))
    a=V.moves(' '.join(FORKS[h]))
    order=live['ranks'][V.board(a).hex()][:4]
    require(len(order)==4 and a[:2]==root,'bad target')
    path=X/('split-'+h+'.json')
    with tempfile.TemporaryDirectory(dir=X) as d:
        folder=Path(d);install_copy(folder,h)
        atomic(V.RUN/(h+'-progress.json'),live)
        s=cls(root,4,seconds*5+60,2100);s.trace=folder/'trace.json'
        ref=V.Referee();s.cautious=False
        result=dict(root=h,policy=V.POLICY,source=live['t'],prefix=V.seq(a),order=[V.co(w) for w in order],
                checks={},graphs={},targets=[],complete=False)
        seen=set()
        def accept(q,t,tag):
            g=V.plan_json(q,t)
            n=V.verify_phase(ref,g,q,4,s.frozen,s.h,max_ply=35)
            k=V.board(q).hex()
            result['graphs'][k]=g;result['checks'][tag]=n
            return n
        try:
            f=main/'backward-v27'/(h+'.json')
            if f.exists():
                z=read(f)
                if z.get('width')==4 and z['policy']==V.POLICY:
                    for key,g in z['entries'].items():
                        q=bytes(g['path'])
                        if V.board(q).hex()!=key or not q.startswith(root):continue
                        try:V.verify_phase(ref,g,q,4,s.frozen,s.h,max_ply=35)
                        except ValueError:continue
                        s.memo[V.board(q)]=V.from_json(g)
            sub={}
            for w in order:
                require(scoped_room(),'STOP')
                q=a+bytes([w]);start=time.monotonic();k=V.board(q)
                s.dead=start+seconds;s.deadmemo.clear()
                s.hole=None;s.visits=0;s.deep_ms=0
                s.limit=s.calls+600;s.max_rank_nodes=s.white_queries+850
                t=s.memo.get(k) or s.phase_search(q,(36-len(q))//2)
                if t:
                    accept(q,t,V.co(w));sub[w]=t
                z=dict(reply=V.co(w),verified=w in sub,checks=result['checks'].get(V.co(w),0),
                       seconds=round(time.monotonic()-start,3),visits=s.visits,hole=s.hole)
                result['targets'].append(z)
                print('REPLY',h,z,flush=True)
                result['needed']={k:v for g in result['graphs'].values() for k,v in required(V,g).items() if live['ranks'].get(k,[])[:len(v)]!=v}
                atomic(path,result)
            if len(sub)==4:
                accept(a[:-1],('g',a[-1],tuple(order),sub),'parent')
            result['complete']=True
            # Keep source rank provenance for every new generated order only.
            result['needed']={}
            for g in result['graphs'].values():
                for k,v in required(V,g).items():
                    require(s.frozen[k][:len(v)]==v,'order changed')
                    if live['ranks'].get(k,[])[:len(v)]!=v:result['needed'][k]=v
            result['metrics']=dict(s.extra)
            atomic(path,result)
            print('FOCUS DONE',h,result['checks'],len(result['needed']),flush=True)
        finally:ref.close();s.done()
if __name__=='__main__':
    h=sys.argv[1];require(h in ROOTS,'root')
    with (X/('split-'+h+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        focus(h,int(sys.argv[2]))
