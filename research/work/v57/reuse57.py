"""Check new cross-opening subtrees on the target side. This pilot writes only to its private rank store."""
from share57 import *
import exact53
from exact53 import aligned,hint,Replay,backward
def run():
    f=restore57();db=HOME57/'mapped.sqlite'
    if not db.exists():copy_db(DB57,db)
    repair8.STORE=seed50.stitch8.STORE=db;supplements(f)
    exact53.tests();exact53.pool=exact53.build(f)
    tips=read(HOME57/'donors.json')
    todo={rt(p):p for p in f.frontier()}
    extra={rt(moves(x['path'])):moves(x['path']) for x in tips if x['target']!='frontier'}
    options={};selected=[]
    for k,p in {**todo,**extra}.items():
        if k in f.ready or k in f.trees:continue
        if any(p[i] not in f.rank.get(rt(p[:i]),[])[:8] for i in range(3,len(p),2)):continue
        candidates=aligned(p)
        if candidates:
            selected.append(p);options[p.hex()]=[hint(*v) for v in candidates]
            print('MATCH',seq(p),[(seq(q),co(backward(t[1],tr)),tr) for tr,q,t in candidates[:3]],flush=True)
    atomic(HOME57/'mapped.json',dict(base=HASH56,profile=ident8(),targets=options))
    if not selected:return
    solve50.Adaptive=Replay;tag=str(HOME57/'mapped-replay')
    work(f,tag,selected,{},42,850,min(4,len(selected)))
    for row in pack(tag):
        print('MAP',seq(bytes.fromhex(row['path'])),row['closed'],len(row['proofs']),row['counts'],flush=True)
    print('END MAP',len(selected),flush=True)
if __name__=='__main__':run()
