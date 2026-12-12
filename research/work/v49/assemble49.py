"""Build candidate full root from separately verified children. No driver state is changed."""
from end49 import *
from close49 import guard,END13,CP,RAW
from seal48 import merge
P9=moves('H8 H9');h9=P9.hex();RELEASE=J/'release';RELEASE.mkdir(exist_ok=True)
def build():
    check49();guard()
    with unit(P9,Forge) as u:
        for x,b in [(J6,'G7'),(Y9+' J10','G8'),('H8 H9','I9')]:
            p=moves(x);t=u.already(p)
            if t is None:
                row=attach(u,p,moves(b)[0])
                require('tree' in row,str(row))
                t=row['tree'];u.memo[board(p)]=t
        g=V.plan_json(P9,t);keys=required(V,g)
        prior=read(RAW/'7061-progress.json')['ranks']
        staged,added=merge(prior,keys)
        require(all(u.ranks[k][:4]==v for k,v in keys.items()),'private ranks')
        d=validate(g,keys,corekey(),35).hex()
        require(t[0]=='g' and t[1]==moves('I9')[0] and seq(t[2])=='G7 J10 I8 I7','root')
        obj=dict(path=seq(P9),nodes=len(g['nodes']),digest=d,profile=corekey().hex(),referee=sha(Path('course-proof').read_bytes()).hex(),
                 width=4,cap=35,graph=g,ranks=keys,extensions=len(added),utc=time.strftime('%F %T UTC',time.gmtime()))
        atomic(RELEASE/'candidate.json',obj);print('ASSEMBLED',d,len(g['nodes']),len(keys),len(added),flush=True)
        return obj
if __name__=='__main__':build()
