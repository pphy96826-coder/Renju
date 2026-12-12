"""Only join an action after all four children pass. Prefer the smaller available strategy."""
from forge48 import *
def collect():
    actions={x:list(row) for x,row in read(J/'starts.json').items()}
    for x,s in [('H8 G10 H7 H9','I8'),('H8 G10','H7'),('H8 G9 G7 I9','F7'),('H8 H10','G7'),('H8 H9','I9')]:
        actions[x]=s.split()
    return actions
def attach(u,p,b):
    rs=u.expand(p,b)
    if not rs or len(rs)!=4:return dict(after=seq(p+bytes([b])),order=[],missing=['unranked'],skipped=True)
    a=p+bytes([b]);kids={};missing=[]
    for w in rs:
        q=a+bytes([w])
        t=u.already(q) or u.direct(q)
        if t:kids[w]=t
        else:missing.append(w)
    row=dict(after=seq(a),order=list(map(co,rs)),missing=list(map(co,missing)))
    if not missing:
        t=('g',b,tuple(rs),kids)
        row['tree']=t;row['n']=len(V.plan_json(p,t)['nodes'])
    return row
def join(u,path,opts):
    p=moves(path);require(u.admissible(p),'path '+path)
    rows=[attach(u,p,moves(b)[0]) for b in opts]
    best=min((z for z in rows if 'n' in z),key=lambda z:z['n'],default=None)
    if best:
        plan=best['tree'];doc=u.save(p,plan);u.memo[board(p)]=plan
        best['proof']=doc
    for row in rows:row.pop('tree',None)
    print('CHECK',path,' / '.join(x['after'].split()[-1]+' '+(str(x['n']) if 'n' in x else 'open '+','.join(x['missing'])) for x in rows),flush=True)
    return rows
def main(tag,sites=None):
    rules();result={};actions=sites or collect()
    for h in ['7051','7060','7052','7061']:
        with unit(bytes.fromhex(h),Forge) as u:
            for p in sorted(actions,key=lambda x:-len(x.split())):
                if len(moves(p))%2 or moves(p)[:2].hex()!=h:continue
                result[p]=join(u,p,actions[p])
    atomic(J/('join-'+tag+'.json'),result)
if __name__=='__main__':main(sys.argv[1])


