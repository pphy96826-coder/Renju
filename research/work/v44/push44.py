"""Bounded DF-PN on fresh three-of-four sites, using private engine checkpoints.
Reopen only the unresolved siblings. Propagate each positive result toward the root."""
from schedule44 import *
import control
def work(h):
    with tempfile.TemporaryDirectory(dir=D) as tmp:
        old=control.install_copy(Path(tmp),h);root=bytes.fromhex(h)
        s=worker(root,4,148,1200);s.trace=Path(tmp)/'trace.json'
        s.test44=True;s.dfpn_secs=0;s.flush_enabled=False
        rows=[];out=[];blocked=[];avoid=[];promoted=[]
        def hit(q):
            key=board(q)
            if key in s.memo:return True
            if not s.graph.options(q,1):return False
            t,_=s.graph.fetch(s.cache44,q,s.frozen,False,True)
            if not t:return False
            s.memo[key]=t
            return True
        def done(q,t,digest,kind):
            obj=V.plan_json(q,t)
            n=verify(s.r,q,obj,4,s.frozen,s.h,35)
            out.append(dict(path=seq(q),digest=digest,graph=obj,ranks=required(V,obj),kind=kind,nodes=n))
        def save():
            extra={k:v for k,v in s.frozen.items() if old['ranks'].get(k)!=v}
            require(all(s.frozen[k][:len(v)]==v for k,v in old['ranks'].items()),'prefix')
            atomic(D/('push-'+h+'.json'),dict(root=h,work=rows,covered=avoid,skipped=blocked,receipts=out,joined=promoted,overlay=extra))
        try:
            s.before()
            early=read(D/('horizon-'+h+'.json'))['sites']
            cand=[moves(z['prefix']+' '+z['missing'][0]) for z in early]
            if h=='7052':
                cand += [moves('H8 H10 G7 I9 H6 '+w) for w in ['G9','F12']]
            if h=='7051':cand += [moves('H8 G10 H7 H9 I8 G8 F7 F5')]
            # prefer small groups at a lower ply. A solved ancestor obsoletes its entire queue.
            window=time.monotonic()+92
            for q in sorted(cand,key=lambda q:(len(q),q)):
                require(ok(),'STOP')
                if any(hit(q[:i]) for i in range(4,len(q)+1,2)):
                    avoid.append(seq(q));continue
                if not all(q[i] in s.frozen.get(board(q[:i]).hex(),[])[:4] for i in range(3,len(q),2)):
                    blocked.append(seq(q));continue
                if time.monotonic()+2>window:break
                require(reachable(q,s.r,s.h),'bad start')
                start=time.monotonic()
                planner=Planner44(s,s.graph,min(19 if len(q)>6 else 39,window-start),520,6)
                t=planner.run(q)
                info=dict(target=seq(q),verified=bool(t),stats=dict(planner.stats),elapsed=round(time.monotonic()-start,3))
                rows.append(info)
                if t:
                    s.memo[board(q)]=t;done(q,t,planner.receipt,'task')
                    while len(q)>2 and ok():
                        a=q[:-1];order=s.frozen.get(board(a).hex(),[])[:4]
                        if len(order)!=4 or q[-1] not in order:break
                        x=s.join44(q,dict(order=list(map(co,order))))
                        if not x:break
                        promoted.append(x);q=a[:-1];done(q,s.memo[board(q)],x['digest'],'parent')
                save();print(h,info['target'],bool(t),len(promoted),flush=True)
            save();print('COMPLETE',h,len(avoid),len(rows),len(out),len(promoted),flush=True)
        finally:s.exports.clear();s.done()
if __name__=='__main__':
    with (D/'push.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        preflight();worker=configure44()
        control.CHECKPOINT=D/'end-6'/'checkpoint'
        require(all('needs_rank' not in read(D/('forced-'+h+'.json'))['counts'] for h in ROOTS),'unresolved ordering')
        with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:
            pool.map(work,ROOTS,chunksize=1)
        print('DONE')
