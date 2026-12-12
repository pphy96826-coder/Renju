"""Give each unresolved crossing an independent search, preserving the order of both witnesses."""
from cross45 import *
from second45 import Adapt
def inner(job):
    w,budget=job
    if not running() or (CROSS/(str(w)+'.json')).exists():return
    C.init()
    try:
        q=LEFT+bytes([w]);start=time.monotonic()
        with tempfile.TemporaryDirectory(dir=A) as td:
            e=RecoveryNative(Path(td)/'corner.tape')
            try:
                e.e.game_ply_cap=35
                s=Adapt(e,w,budget)
                rows,_=e.step(q,2600,5)
                s.seeds[board(q)]=[dict(b=r['move'],pv=r['pv']) for r in rows]
                t=s.expand(q,s.dead)
            finally:e.close()
        n=other=0
        if t:
            n=keep(w,t,'deep continuation')
            if not exists(w):
                base=PRE+bytes([w]);a=base+moves('H6')
                if (not C.pins.get(board(base)) or C.pins[board(base)][0]==a[-1]) and check_action(C.judge,base,a[-1]):
                    z=rescue.rescue(C.cover(dict(path=a.hex(),order=[],lines=[[m] for m in fives(a)])))
                    if list(points(int(z['missing'],16)))==[LEFT[-2]]:
                        require(board(a+bytes([LEFT[-2]]))==board(q),'wrong arrival')
                        strategy=dict(black=a[-1],groups=z['hits'],subs={str(LEFT[-2]):t})
                        other=commit(w,strategy,'back from H7')
        atomic(folder/(str(w)+'.json'),dict(w=w,coord=co(w),nodes=n,main=other,ms=round(1000*(time.monotonic()-start)),stats=dict(s.stat),tried=s.tried))
        print('CORNER',co(w),n,other,dict(s.stat),flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    checksite();folder=SHELF/sys.argv[1];folder.mkdir(exist_ok=False)
    todo=[int(f.stem) for f in (CROSS/'open').glob('*.json') if not (CROSS/f.name).exists()]
    jobs=[(w,118 if not exists(w) else 44) for w in sorted(todo,key=lambda v:(exists(v),v))]
    print('NEXT',[(co(w),s) for w,s in jobs],flush=True)
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(inner,jobs,chunksize=1)
    print('DONE')
