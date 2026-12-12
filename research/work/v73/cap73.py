"""Check a second, 28-ply, position under the 35-ply cap."""
import trap73 as t,compare73 as c
from pathlib import Path
def run():
    out=[]
    for exe in (t.EXE,Path('rapfi-rollout/build/pbrain-rapfi').resolve()):
        c.EXE=exe;c.init()
        s='H8 D8 I5 I3 H4 F1 E5 D6 B10 F8 F4 C5 J12 K1 I8 G9 F6 C7 N2 B4 G5 M11 D7 O9 I6 O11 H7 N13'
        p=t.seq(s)
        inside=all(c.V.in_area(v,p[:i]) for i,v in enumerate(p) if i)
        if not inside:raise ValueError('outside')
        for ms in [100,500,2000]:
            for free in [False,True]:
                old=c.V.in_area
                try:
                    if free:c.V.in_area=lambda x,p:True
                    z=c.native(c.engine,p,ms)
                finally:c.V.in_area=old
                print(ms,free,inside,z['final'],flush=True)
                out.append(dict(pos=s,p=p.hex(),inside=inside,engine=c.digest(exe),ms=ms,unrestricted=free,**z))
        c.engine.close()
    (t.HERE.parent/'cap73.json').write_bytes(t.encoded(out))
if __name__=='__main__':run()
