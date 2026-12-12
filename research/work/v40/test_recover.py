"""Requery the actual H10 position, then inject a parser failure and check recovery."""
import json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
from coverage import BASE, require, scoped_room, atomic
from recover import RecoveryNative,parser_fault
require(scoped_room(),'stop')
p=V.moves('H8 H10 H6 H9 F8 G7 G6 F6 I8 G8 H7 F5 I7 I10 F7 I4 J6 K12 J11 G9 K10 J9 H5 H4 I6 K6 I9 I5')
require(V.valid(p) and len(p)==28,'board')
tests={}
with tempfile.TemporaryDirectory(dir=BASE) as d:
    n=RecoveryNative(Path(d)/'native.tape')
    try:
        n.e.game_ply_cap=35
        n.reuse_tt=True
        for ms in [500,3500]:
            rows,tape=n.step(p,ms,4)
            require(rows and all(r['move'] not in p and V.in_area(r['move'],p) for r in rows),'moves')
            tests[str(ms)]=dict(warm=n.e.last_warm,moves=[V.co(r['move']) for r in rows],native=len(tape),restarts=n.restarts)
        def failed(*args,**kwargs):
            n.f.write_text('bad partial tape\n')
            raise RuntimeError(parser_fault(3500))
        old=n.e
        with patch.object(old,'query',side_effect=failed):
            rows,tape=n.step(p,3500,4,excluded=(rows[0]['move'],))
        require(n.e is not old and old.p.poll() is not None and not n.e.last_warm and n.e.game_ply_cap==35,'bad reset')
        require(rows and tests['3500']['moves'][0] not in [V.co(r['move']) for r in rows],'lost exclusion')
        tests['injected']=dict(warm=n.e.last_warm,cap=n.e.game_ply_cap,moves=[V.co(r['move']) for r in rows],native=len(tape),restarts=n.restarts)
        for tag,msg,count in [('unrelated','Rapfi protocol: different',1),('wrong_ms',parser_fault(500),1),('repeated',parser_fault(3500),2)]:
            with patch.object(V.Deep,'query',side_effect=RuntimeError(msg)) as mock:
                try:n.step(p,3500,4)
                except RuntimeError as x:require(str(x)==msg and mock.call_count==count,'unexpected handling')
                else:raise ValueError('fault ignored')
                tests[tag]=dict(propagated=True,calls=mock.call_count)
    finally:n.close()
atomic(BASE/'recover-tested.json',tests)
print(tests)

