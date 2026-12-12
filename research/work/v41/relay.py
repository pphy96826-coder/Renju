"""Back up one verified public line across frozen defenses with a bounded work limit."""
from focus import *
import ledger

def run(h,step=35,budget=500):
    require(h in ('7060','7061') and scoped_room(),'policy')
    main=V.RUN;root=bytes.fromhex(h)
    live=read(main/(h+'-progress.json'))
    require(live['width']==4 and live['max_ply']==35 and live['policy']==V.POLICY,'policy')
    line=V.moves(RAW['pu' if h=='7060' else 'hua'])
    f=read(X/('focus-'+h+'.json'))
    require(f['complete'] and f['checks'].get('parent'),'first anchor not closed')
    N.Native=RecoveryNative
    cls=advance.adapt(V,TX.make_search(V,V.Search,TX.load_index(V)))
    out=X/('relay-'+h+'.json')
    with tempfile.TemporaryDirectory(dir=X) as d:
        folder=Path(d)
        install_copy(folder,h)
        atomic(V.RUN/(h+'-progress.json'),live)
        s=cls(root,4,budget,4500);s.trace=folder/'trace.json';s.cautious=False
        end=time.monotonic()+budget
        src=dict(s.frozen);result=dict(root=h,policy=V.POLICY,source=live['t'],cap=35,levels={},graphs={},needed={},complete=False)
        def retain(p,t):
            g=V.plan_json(p,t)
            n=V.verify_phase(s.r,g,p,4,s.frozen,s.h,max_ply=35)
            require(n==len(g['nodes']),'reachability')
            k=V.board(p).hex()
            result['graphs'][k]=g
            for kk,v in required(V,g).items():
                if src.get(kk,[])[:len(v)]!=v:result['needed'][kk]=v
            s.memo[V.board(p)]=t
            return n
        try:
            q=line[:16];k=V.board(q).hex()
            t,patch=ledger.stage(V,s,q,f['graphs'][k],f['needed'])
            s.frozen.update(patch);n=retain(q,t)
            result['levels']['16']=dict(checks=n)
            atomic(out,result)
            for level in range(14,1,-2):
                if time.monotonic()>=end or not scoped_room():break
                p=line[:level];b=line[level];a=line[:level+1]
                order=s.frozen.get(V.board(a).hex(),[])[:4]
                if len(order)!=4:break
                rec=dict(prefix=V.seq(a),order=list(map(V.co,order)),replies={},checks=0)
                result['levels'][str(level)]=rec
                sub={}
                for w in order:
                    if time.monotonic()>=end or not scoped_room():break
                    start=time.monotonic();s.dead=min(end,start+step)
                    s.hole=None;s.visits=0;s.deadmemo.clear();s.deep_ms=0
                    s.limit=s.calls+320;s.max_rank_nodes=s.white_queries+480
                    q=a+bytes([w]);t=s.memo.get(V.board(q))
                    if not t:t=s.phase_search(q,(36-len(q))//2)
                    z=dict(seconds=round(time.monotonic()-start,3),checks=0)
                    if t:
                        sub[w]=t;z['checks']=retain(q,t)
                    else:z['hole']=s.hole
                    rec['replies'][V.co(w)]=z
                    print('RELAY',h,level,V.co(w),z,flush=True)
                    atomic(out,result)
                if len(sub)!=4:break
                t=('g',b,tuple(order),sub)
                rec['checks']=retain(p,t)
                atomic(out,result)
                print('ADVANCE',h,level,rec['checks'],flush=True)
            result['complete']=True;atomic(out,result)
        finally:s.done()
if __name__=='__main__':
    h=sys.argv[1]
    with (X/('relay-'+h+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(h,55,480)
