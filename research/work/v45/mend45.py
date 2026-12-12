"""Repair copied templates that failed, without changing any successful record."""
from enter45 import *
class Project(Transfer):
    def attempt(self,p,t):
        if 'black' not in t or V.extends_white_five(p):return
        return super().attempt(p,t)
def mend(w):
    record=SHELF/'copy'/(str(w)+'.json')
    if not running() or not record.exists() or read(record)['nodes'] or exists(w):return
    q=PRE+bytes([w])
    C.init()
    try:
        start=time.monotonic();p=Project()
        p.limit=start+7;chosen=None
        for old,u in donors:
            chosen=p.attempt(q,u)
            if chosen:break
        n=0;way=None;errors=[]
        if chosen:
            way='repair '+co(old)
            try:n=commit(w,chosen,way)
            except ValueError as exc:errors.append(str(exc))
        hist=[]
        if not n and running() and w!=moves('H7')[0]:
            with tempfile.TemporaryDirectory(dir=A) as td:
                e=RecoveryNative(Path(td)/'patch.tape')
                try:
                    e.e.game_ply_cap=35
                    solve=ParentSolve(e,w,23)
                    key=board(q)
                    extra=[]
                    for b in moves('J7 H5 H6 I7 H7'):
                        if b in q:continue
                        extra.append(b)
                    solve.moves[key]=extra
                    if C.pins.get(key):solve.moves[key]=[C.pins[key][0]]
                    solve.good.update(p.memo)
                    chosen,hist=solve.try_one()
                finally:e.close()
            if chosen:
                way='search'
                try:n=commit(w,chosen,way)
                except ValueError as exc:errors.append(str(exc))
        atomic(folder/record.name,dict(w=w,coord=co(w),source=way,nodes=n,elapsed=round(time.monotonic()-start,3),history=hist,errors=errors))
        print('PATCH',co(w),n,way,len(p.memo),errors,flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    with (SHELF/'mend.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        folder=SHELF/sys.argv[1];folder.mkdir(exist_ok=False)
        r=Referee()
        try:available=domain(r)
        finally:r.close()
        donors=[(w,load(w)) for w in moves('E7 J8 I8 K6')]
        jobs=sorted([w for w in available if (SHELF/'copy'/(str(w)+'.json')).exists() and not exists(w)],key=lambda w:V.rate(w,PRE),reverse=True)
        print('START',len(jobs),flush=True)
        with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(mend,jobs,chunksize=1)
        print('DONE')
