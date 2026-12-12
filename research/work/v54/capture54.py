"""Keep order provenance from the paired experiment separate from either live store."""
import time,sqlite3
from pathlib import Path
here=Path(__file__).resolve().parent.parent
last=here.parent/'solver-v53'
d,=last.glob('tmp*/bench0.sqlite')
for j in range(4):
    out=here/('order-trial'+str(j)+'.sqlite')
    src=d.with_name('bench'+str(j)+'.sqlite')
    for _ in range(140):
        if (here/'STOP').exists() or (last/'STOP').exists():raise SystemExit('stop')
        if src.exists() and (j==3 or next(last.glob('bench-'+str(j)+'-*/summary.json'),None) is not None):
            with sqlite3.connect(src.as_uri()+'?mode=ro',uri=True) as a,sqlite3.connect(out) as b:a.backup(b)
            a.close();b.close()
            if j!=3:break
        if not d.exists():break
        time.sleep(1.25)
    print('BACKUP',j,out.exists(),flush=True)
