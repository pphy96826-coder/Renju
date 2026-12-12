from exact20 import *
from pv import run as batchrun
def join(db,n,nm):
    good=[]
    for z in [p,mkey(p)]:
        q=z[:n];a=z[:n+1];t=closed(db,seq(a[3:]))
        if t:
            print('verified',seq(q),check(q.hex(),t),flush=True);good.append([q.hex(),t,0])
    if good:dump(BASE/(nm+'.json.gz'),good)
def go():
    v=load_data(['shortcut','20short']);join(v,18,'w18')
    batchrun([z[:n]for n in [17,15,13]for z in [p,mkey(p)]],'sqspan')
    v.update(load_data(['sqspan']))
    for n in [16,14,12]:join(v,n,'w'+str(n))
if __name__=='__main__':go()
