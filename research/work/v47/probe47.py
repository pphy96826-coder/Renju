"""Read-only scout. Each candidate remains a hint until an original-referee proof exists."""
from pathlib import Path
import sys,os
HOME47=Path(__file__).resolve().parents[1];BASE46=HOME47.parent/'solver-v46'
sys.path.insert(0,str(BASE46/'src'))
from stitch46 import *
def go():return live() and not (HOME47/'STOP').exists()
def after(k):return moves(read(OUT/('map-'+k+'.json'))['after'])
LEFT=after('altH12F11')+moves('G10')
RIGHT=after('g6alt')+moves('H12')
TOP=after('h11')
def scout(pair):
    tag,q=pair
    if not go():return
    r=Referee();b=Batch()
    try:
        require(reachable(q,r,b.pins),'prefix')
        with tempfile.TemporaryDirectory(dir=HOME47) as td:
            e=RecoveryNative(Path(td)/'trial.tape')
            try:
                e.e.game_ply_cap=35
                rows,_=e.step(q,11000,8)
            finally:e.close()
        opts=[]
        for z in rows:
            m=z['move'];a=q+bytes([m]);pin=b.pins.get(board(q))
            if not V.in_area(m,q) or (pin and pin[0]!=m) or not check_action(r,q,m):continue
            x=b.block(a,offers(a),budget=6,rescue=25)
            if x is None:continue
            g,gaps=x
            opts.append(dict(after=seq(a),move=co(m),score=z['eval'],pv=seq(bytes(z['pv'])),points=gaps,groups=g))
        atomic(folder/(tag+'.json'),dict(path=seq(q),opts=opts))
        print(tag,[(d['move'],d['score'],len(d['points'])) for d in opts[:4]],flush=True)
    finally:b.close();r.close()
if __name__=='__main__':
    ready()
    folder=HOME47/sys.argv[1];folder.mkdir(exist_ok=False)
    tasks=[('left',LEFT),('right',RIGHT)]
    for k in ['cross','d7alt']:
        for v in status(k)[0]:
            tasks.append((k+co(v),after(k)+bytes([v])))
    tasks.extend([('left16',TOP+moves('H12')),('right16',TOP+moves('F6'))])
    with mp.get_context('fork').Pool(5,maxtasksperchild=1) as pool:pool.map(scout,tasks,chunksize=1)
    print('END')
