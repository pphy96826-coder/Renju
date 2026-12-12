"""Independent horizon scan. Recheck all geometrically possible Black choices on each residual 32-ply task."""
from pair62 import *
import horizon62 as hz
def run():
    f=init();locked62()
    with tempfile.TemporaryDirectory(dir=HOME62) as td:
        db=Path(td)/'end.sqlite';copy_db(DB62,db);bind62(f,db)
        u=Local8(td);u.counts=Counter();rows=[];stats=Counter()
        try:
            for h,paths in read(HOME62/'joint.json')['todo'].items():
                for k in paths:
                    p=bytes.fromhex(k)
                    if len(p)!=32:continue
                    opts=hz.remaining(p);checks=[]
                    if opts is None:stats['direct']+=1;continue
                    for b,wins in opts:
                        z=dict(b=b,wins=wins)
                        checks.append(z)
                        if not V.in_area(b,p):z['outcome']='area';continue
                        if board(p) in u.pins and b!=u.pins[board(p)][0]:z['outcome']='pin';continue
                        legal=check_action(u.r,p,b)
                        if legal is None:z['outcome']='illegal';continue
                        if not legal:z['outcome']='terminal';continue
                        a=p+bytes([b]);z['old']=rt(a) in f.rank
                        ws=u.rank8(p,b);z['order']=ws
                        if len(ws)!=8:z['outcome']='unknown';continue
                        if len(wins)==1 and wins[0] in ws:z['outcome']='blocked'
                        else:z['outcome']='needs_check'
                    stats.update(v['outcome'] for v in checks)
                    cut=all(v['outcome'] in ('area','illegal','blocked','pin') for v in checks)
                    rows.append(dict(origin=h,path=k,actions=checks,cut=cut))
                    stats['cut']+=cut;stats['geometry']+=not opts
                    if len(rows)%10==0:print('ENDINGS',len(rows),stats,flush=True)
            atomic(HOME62/'horizon.json',dict(base=HASH61,profile=ident8(),stats=stats,rows=rows))
            print('END LIMIT',len(rows),stats,flush=True)
        finally:u.close()
if __name__=='__main__':run()
