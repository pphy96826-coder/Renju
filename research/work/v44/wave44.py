"""Explore the remaining frozen sister replies from the same ranked policy in private checkpoints."""
import cascade44 as c
from cascade44 import *
TARGETS={
 'h10-g9':'H8 H10 G7 I9 H6 G9',
 'h10-f12':'H8 H10 G7 I9 H6 F12',
 'h9-k12':'H8 H9 I9 G7 J10 I8 J7 J9 K10 I10 K8 K12',
 'g10-j7':'H8 G10 H7 H9 I8 J7',
 'g10-j8':'H8 G10 H7 H9 I8 J8'}
def work(args):
    name,secs=args
    q=moves(TARGETS[name]);h=q[:2].hex();db=Graph()
    folder=D/('wave-'+name);folder.mkdir(exist_ok=False)
    c.D=folder
    try:
        with sandbox(q[:2],35,secs+60) as s:
            require(reachable(q,s.r,s.h),'illegal start')
            require(q[-1] in s.frozen.get(board(q[:-1]).hex(),[])[:4],'not in frozen prefix')
            initial=set(s.frozen)
            driver=Cascade(h,s,q,db)
            driver.run(secs)
            rows=[];limit=time.monotonic()+14
            keep={board(p):p for p in [bytes.fromhex(k) for k in s.paths if k.startswith(q.hex())]}
            keep.update({board(bytes(g['path'])):bytes(g['path']) for g in s.newfrags.values()})
            for k in sorted(keep,key=len):
                if time.monotonic()>limit or len(rows)>=150 or not ok():break
                t=s.memo.get(k)
                if t and t[0]=='g' and not db.options(keep[k],1):
                    child=keep[k];doc=V.plan_json(child,t)
                    if len(doc['nodes'])>800:continue
                    rid=db.put(s.r,child,doc,s.frozen,'wave44')
                    rows.append(dict(path=seq(child),nodes=len(doc['nodes']),digest=rid.hex()))
            extra={k:v for k,v in s.frozen.items() if k not in initial}
            note=dict(name=name,target=TARGETS[name],new_parents=rows,candidate_ranks=extra,authoritative=False)
            atomic(folder/'resume.json',note)
            print('WAVE',name,len(rows),len(extra),flush=True)
    finally:db.close()
if __name__=='__main__':
    with (D/'wave.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        todo=[k for k in TARGETS if not (D/('wave-'+k)).exists()]
        if todo:
            with mp.get_context('fork').Pool(3,maxtasksperchild=1) as pool:
                pool.map(work,[(k,int(sys.argv[1])) for k in todo],chunksize=1)
        print('DONE')
