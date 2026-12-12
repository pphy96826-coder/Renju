"""Enumerate legal tactical alternatives in small critical positions. Ranking hints do not close nodes."""
from seek46 import *
SITES={'g8':'G8 H6 H7','g8root':'G8','i10':'H7 G8 I10','d10':'H7 G8 E6 F8 E8 E9 D10','h11':'H7 G8 E6 F8 E8 E9 H6','i6':'H7 G8 E6 F8 E8 E9 H6 H11 I6'}
def one(key):
    C.init();b=Batch()
    try:
        q=P7+moves(SITES[key]);pin=C.pins.get(board(q));hits=[]
        with tempfile.TemporaryDirectory(dir=OUT) as td:
            e=RecoveryNative(Path(td)/'hints.tape')
            try:
                e.e.game_ply_cap=35
                rows,_=e.step(q,2050,10)
            finally:e.close()
        candidates=[pin[0]] if pin else [m for m in sorted(set(range(225))-set(q),key=lambda w:V.rate(w,q),reverse=True) if V.in_area(m,q)]
        order=[t['move'] for t in rows]
        for m in candidates:
            if not live():break
            rs=check_action(C.judge,q,m)
            if not rs:continue
            a=q+bytes([m]);u=b.block(a,offers(a))
            if not u:continue
            n=len(u[1])
            hits.append(dict(b=m,move=co(m),count=n,gaps=list(map(co,u[1])) if n<30 else [],rank=order.index(m)+1 if m in order else 999))
        hits.sort(key=lambda t:(t['count'],t['rank']))
        obj=dict(path=seq(q),pinned=bool(pin),rows=[dict(b=co(t['move']),pv=seq(bytes(t['pv'])),score=t['eval']) for t in rows],hits=hits)
        atomic(folder/(key+'.json'),obj)
        print(key,len(hits),sum(t['count']<=20 for t in hits),[(t['move'],t['count'],t['rank']) for t in hits[:7]],flush=True)
    finally:b.close();C.judge.close()
if __name__=='__main__':
    ready();folder=OUT/'options';folder.mkdir(exist_ok=False)
    with mp.get_context('fork').Pool(3,maxtasksperchild=1) as pool:pool.map(one,list(SITES),chunksize=1)
    print('END')
