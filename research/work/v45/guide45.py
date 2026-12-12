"""Obtain real 35-ply hints for still-missing direct and second-level defenses. No proof claims."""
from bridge45 import *
import tempfile
def tasks():
    for path in sorted(BRIDGE.glob('[0-9]*.json')):
        row=read(path)
        if row['proved']:continue
        p=AFTER+bytes([row['w']]);children=[p]
        for trial in row['trace']:
            if trial['count']>8:continue
            b=moves(trial['black'])
            children.extend([p+b+moves(w) for w in trial['first']])
        yield row['w'],children
def work(job):
    w,qs=job
    checked=[];r=Referee()
    try:
        with tempfile.TemporaryDirectory(dir=A) as td:
            e=RecoveryNative(Path(td)/'hints.tape')
            try:
                e.e.game_ply_cap=35
                for q in qs:
                    require(running(),'STOP')
                    results,_=e.step(q,1100 if len(q)==12 else 215,3)
                    valid=[]
                    for row in results:
                        b=row['move']
                        if b in q or not V.in_area(b,q):continue
                        ans=check_action(r,q,b)
                        if ans is None:continue
                        valid.append(dict(b=b,move=co(b),score=row['eval'],depth=row['depth'],pv=row['pv']))
                    checked.append(dict(path=seq(q),choices=valid))
            finally:e.close()
        atomic(A/('guide-'+str(w)+'.json'),checked)
        print(co(w),[(x['move'],x['score']) for x in checked[0]['choices']],len(checked),flush=True)
    finally:r.close()
if __name__=='__main__':
    with (A/'guide.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:pool.map(work,list(tasks()),chunksize=1)
        print('DONE')
