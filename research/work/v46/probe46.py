"""Probe candidate attacks at White 10. Counts are first-layer work estimates only."""
from f9 import *
PRE=P7;SHELF=OUT/'survey';SHELF.mkdir(exist_ok=True)
def probe(w):
    C.init()
    try:
        q=PRE+moves(w);rows=[]
        with tempfile.TemporaryDirectory(dir=A) as td:
            e=RecoveryNative(Path(td)/'scout.tape')
            try:
                e.e.game_ply_cap=35
                candidates,_=e.step(q,850,4)
            finally:e.close()
        opts=[t['move'] for t in candidates]
        opts+=list(moves("I6 H6 G8 H7 I10 G6"))
        for b in dict.fromkeys(opts):
            if b in q or not V.in_area(b,q) or not check_action(C.judge,q,b):continue
            if C.pins.get(board(q)) and b!=C.pins[board(q)][0]:continue
            a=q+bytes([b])
            offer=[[m] for m in fives(a)]+[[v] for v,x,y in shapes(a)]
            z=rescue.rescue(C.cover(dict(path=a.hex(),order=[],lines=offer)))
            gaps=list(points(int(z['missing'],16)))
            rows.append(dict(b=co(b),n=len(gaps),moves=list(map(co,gaps[:16])),pv=next([cl.group(t['pv']) for t in candidates if t['move']==b].__iter__(),'')))
        atomic(SHELF/('scout-'+w+'.json'),rows)
        print(w,[(x['b'],x['n']) for x in rows],flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    with mp.get_context('fork').Pool(3,maxtasksperchild=1) as pool:pool.map(probe,['A15','H7','G8','F8','I10','I6','H6','F6','G6','G10','J8','J7','E7','E8','I7','I8'],chunksize=1)

