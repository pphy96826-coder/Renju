from root48 import *
from focus13 import *
X=R1+' E10 F6 E8';XK=R2+' G9 K8 H10';XJ=R2+' G9 J7 H7';XG=A7+' I10 J11 J9'
XL=R4+' J12 L10';XH=R4+' J12 H11';XY=Y7+' I8'
probes=[X,XK,XJ,XG,XL,XH,XY,XY+' G10 J11',XY+' G10 K10',XY+' K11 L12',R1+' E10',A5+' I8',Y9+' G7',Y9+' J10']
def sample49(s):
    q=moves(s)
    with unit(q,Forge) as u:
        if not u.admissible(q):
            print('SKIP',s,flush=True);return q.hex(),dict(q=s,rows=[])
        u.e.reuse_tt=True
        rows,tape=u.e.step(q,28500,3)
        print(s,[(co(t['move']),t['eval'],seq(t['pv'][:7])) for t in rows],flush=True)
        return q.hex(),dict(q=s,rows=rows)
def scan(paths,name):
    rules()
    with mp.get_context('fork').Pool(9,maxtasksperchild=1) as pool:items=pool.map(sample49,paths,chunksize=1)
    atomic(J/(name+'.json'),dict(items))
if __name__=='__main__':scan(probes,'pilot')

