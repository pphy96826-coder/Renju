from i13 import *
from pv import run
import finalK
def proof():
    for d,m,c,p in [(15,1,550000,1),(17,5,1500000,2),(19,0,2900000,3)]:
        t,s=solve(q,b=pt('J12'),d=d,mode=m,cap=c,prep=p,width=11)
        if t:save(t);return
        print('no',d,m,s['ticks'],outpoint(s['refute']),flush=True)
    pv=report('rK8I13')[q.hex()][0][-1];actions=[q+bytes(pv[:j])for j in range(1,min(8,len(pv)+1),2)]
    run(actions,'i13fill')
    db=load_data(['i13fill'])
    for a in reversed(actions):
        t=closed(db,seq(a[3:]))
    if t:save(t);return
if __name__=='__main__':
    proof()
    if (BASE/'replyK.json.gz').exists():finalK.branch()
