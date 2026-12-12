"""Inspect eligible black 7 moves under white 6 and their existing frozen replies. No graph writes."""
from piece47 import *
def inspect_one(w):
    q=ANCHOR[:5]+bytes([w]);b=Batch();r=Referee()
    try:
        with tempfile.TemporaryDirectory(dir=HOME47) as td:
            e=RecoveryNative(Path(td)/'rank.tape')
            try:
                e.e.game_ply_cap=35
                rows,_=e.step(q,8100,10)
            finally:e.close()
        opts=[row['move'] for row in rows]+list(moves('H9 H6 F8 F9 I6 H5 E6 G8'))
        frozen=read(OUT/'end-10/checkpoint/width-v21/7060-progress.json')['ranks']
        hits=[]
        for m in dict.fromkeys(opts):
            if m in q or not V.in_area(m,q) or not check_action(r,q,m):continue
            a=q+bytes([m]);u=b.block(a,offers(a))
            if not u:continue
            ranks=frozen.get(board(a).hex(),[])[:4]
            entry=dict(after=seq(a),m=co(m),ranks=list(map(co,ranks)),inc=[co(k) for k in ranks if k in u[1]],missing=u[1],n=len(u[1]),info=next((dict(score=t['eval'],pv=seq(bytes(t['pv']))) for t in rows if t['move']==m),None))
            hits.append(entry)
        atomic(HOME47/('choices-'+co(w)+'.json'),hits)
        print(co(w),[(x['m'],x['n'],x['inc'],(x['info'] or {}).get('score')) for x in hits[:7]],flush=True)
    finally:b.close();r.close()
if __name__=='__main__':
    ready()
    with mp.get_context('fork').Pool(3,maxtasksperchild=1) as pool:pool.map(inspect_one,moves('E7 H7 I8'),chunksize=1)
