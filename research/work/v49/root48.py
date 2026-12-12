"""Rank-constrained parallel search on exact subtrees, independent from the running search."""
from pathlib import Path
import sys
J=Path(__file__).resolve().parent.parent
HOME48=J.parent/'solver-v48'
sys.path.insert(1,str(HOME48/'src'))
sys.path.insert(2,str(HOME48/'extra'))
S=J.parent/'solver-v47'
sys.path.insert(0,str(S/'src'))
from next12 import *
from graph43 import required,room
import sqlite3,contextlib
def ok48():return go() and room() and not (J/'STOP').exists() and not (HOME48/'STOP').exists()
def rules():
    require(ok48() and read(S/'smoke12.json')['ok'],'not ready')
    state=read(import47.driver.STATE);m=read(MAIN/'manifest.json')
    require(state['width']==4 and state['round']==13 and m['width']==4 and m['max_ply']==35,'driver moved')
    require(read(PUB/'installed.json')['passed'] and sha(Path('course-proof').read_bytes()).hex()==read(S/'verified.json')['judge'],'profile')
def newg():
    g=IndexedGraph.__new__(IndexedGraph);g.id=corekey();g.pins=V.proof_pins(True);g.width=4;g.cap=35
    g.db=sqlite3.connect((Y/'graph.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=15)
    return g
AIMS=['H8 G10 H7 F9','H8 G10 H7 I9','H8 G10 H7 H9 I8 J7','H8 G10 H7 H9 I8 J8','H8 G10 I8 G8 G7 I10','H8 G9 G7 I9 F7 E7','H8 G9 G7 I9 F7 H7','H8 G9 G7 I9 F7 I8','H8 H9 I9 J10','H8 H9 I9 I8','H8 H9 I9 I7','H8 H10 G7 F6','H8 H10 G7 J8','H8 H10 G7 G8']
def samples(text):
    p=moves(text);g=newg();r=Referee()
    try:
        require(ok48() and reachable(p,r,g.pins),'invalid')
        rank=read(MAIN/(p[:2].hex()+'-progress.json'))['ranks']
        require(all(p[j] in rank.get(board(p[:j]).hex(),[])[:4] for j in range(3,len(p),2)),text)
        docs=g.options(p,1)
        with tempfile.TemporaryDirectory(dir=J) as td:
            e=RecoveryNative(Path(td)/'scratch')
            try:
                e.e.game_ply_cap=35
                rows,_=e.step(p,5600,4)
            finally:e.close()
        print(text,'old',len(docs),[(co(v['move']),v.get('eval'),seq(v['pv'][:6])) for v in rows],flush=True)
        return dict(path=text,found=len(docs),rows=rows)
    finally:r.close();g.db.close()
if __name__=='__main__':
    rules()
    with mp.get_context('fork').Pool(7,maxtasksperchild=1) as pool:
        rows=pool.map(samples,AIMS)
    atomic(J/'roots.json',rows)


