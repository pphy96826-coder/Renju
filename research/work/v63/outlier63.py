"""Check rejected best moves in the paired budget experiment with the unmodified referee."""
from base63 import *
f=init63();db=HOME63/'paired.sqlite';use(f,db);supplements(f)
with tempfile.TemporaryDirectory(dir=HOME63) as td:
    u=Local8(td);u.counts=Counter()
    try:
        out=[]
        for row in read(HOME63/'paired.json')['rows']:
            p=bytes.fromhex(row['p'])
            for b,z in row['tests'].items():
                if z['state']!='ineligible':continue
                b=int(b);reason=V.ask_many(u.r,[(p,dict(black=b))])[0]
                trial=dict(p=p.hex(),b=b,reply=reason,pinned=bool(board(p) in u.pins),area=V.in_area(b,p))
                if not reason.get('error'):trial['white_count']=len(u.rank8(p,b))
                print('OUTLIER',seq(p),seq([b]),str(trial)[:280],flush=True)
                out.append(trial)
        atomic(HOME63/'outliers.json',dict(base=HASH62,rows=out))
    finally:u.close()

