from many50 import *
from transfer50 import Library,rankpath
def candidates(f):
    order=read(J8/'scope.json')['order']
    old=read(J8/'priority-order.json')
    prior={rt(bytes.fromhex(x['path'])):dict(closure=x['closure'],tried=j<old['selected']) for j,x in enumerate(old['rows'])}
    rows=[]
    for q in map(bytes.fromhex,read(F4/'frontier.json')['paths']):
        k=rt(q)
        if k[0] not in ROOTS:continue
        rows.append(dict(q=q.hex(),r=rankpath(q,f.rank,order,rt),**prior[k]))
    return rows
def survey():
    f=faster();rows=candidates(f);t=time.monotonic()
    db=Library(f.trees);print('INDEX',len(db.table),len(db.seen),time.monotonic()-t,flush=True)
    for x in rows:
        q=bytes.fromhex(x['q']);order=f.rank[rt(q[:-1])][:8]
        x['hints']=[(tag,i,b,src,t[0]) for tag,i,b,src,t in db.proposals(q,order)]
    atomic(U/'transfer.json',dict(profile=ident8(),rows=rows))
    print(len(rows),Counter((r['hints'][0][0] if r['hints'] else 'none') for r in rows),flush=True)
    print('TRANSFORMS',Counter(i for r in rows for tag,i,*_ in r['hints']))
    print('DEEP',Counter(len(x['q'])//2 for x in rows if x['hints']))
if __name__=='__main__':survey()
