"""Experimental isolated comparison. Recheck a Black four-three after its forced block."""
from pathlib import Path
import subprocess,hashlib,os
import trap73 as t,compare73 as c
dir=t.HERE.parent/'window'
header=Path('game/wincheck.h')
raw=(Path('rapfi-rollout/rapfi/Rapfi')/header).read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=='9552bf045e97b1ed07dcf3bed9668398cab30fbe6030269dfb315c167a69f128'
old='''                bool     isFakeCMove = Rule == Rule::RENJU && b.p4Count(self, B_FLEX4) == 0;'''
new=old+'''
                if (Rule == Rule::RENJU && self == BLACK && !isFakeCMove
                    && defendP4 < E_BLOCK4) {
                    b.move<Rule, Board::MoveType::NO_EVAL>(defendMove);
                    isFakeCMove = b.p4Count(self, B_FLEX4) == 0
                                  || b.p4Count(oppo, A_FIVE) != 0;
                    b.undo<Rule, Board::MoveType::NO_EVAL>();
                }'''
assert raw.count(old)==1
(dir/'src'/header).write_text(raw.replace(old,new))
build=dir/'build'
subprocess.run(['cmake','--build',str(build),'-j','3'],check=True)
dest=dir/'guard';dest.mkdir(exist_ok=True)
t.EXE=c.EXE=build/'pbrain-rapfi';t.HERE=dest/'src'
t.test()
import json
s=json.loads((dir.parent/'cap73.json').read_bytes())[0]['pos'];p=t.seq(s)
out=[]
for ms in (100,500,2000):
    for free in (False,True):
        oldarea=c.V.in_area
        try:
            if free:c.V.in_area=lambda m,p:True
            z=c.native(c.engine,p,ms)
        finally:c.V.in_area=oldarea
        out.append(dict(pos=s,p=p.hex(),ms=ms,unrestricted=free,engine=c.digest(c.EXE),**z))
        print('CAP',ms,free,z['final'],flush=True)
(dest/'cap73.json').write_bytes(t.encoded(out))
