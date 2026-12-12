from library79 import *
from sym.symmetry import REPS,images
from math import hypot,fsum
TITLE=('原方向','A15–O1 对角镜像','左右镜像','顺时针 90°','上下镜像','逆时针 90°','旋转 180°','A1–O15 对角镜像')
def rank():
    roots=readfile(DATA/'density79.json');plans={}
    for w in REPS:
        if name(w)in roots:continue
        result=[]
        for p in ROOTS:
            src=name(p[1]);d=roots[src]
            count=[a+b for a,b in zip(d['black'],d['win'])]
            require(sum(count)==d['edges']+222 and sum(d['win'])==sum(d['length']) and not any(d['length'][::2]),'histogram')
            for k,g in enumerate(tr.D4):
                x=tr.INV[k][w]
                dist=[hypot(i%15-x%15,i//15-x//15)for i in range(225)]
                def mean(v):return round(fsum(a*b for a,b in zip(v,dist))/sum(v),8)
                near=sum(v for i,v in enumerate(count)if max(abs(i%15-x%15),abs(i//15-x//15))<=2)/sum(count)
                require(g[p[2]]!=w and guard(bytes([112,w]),g[p[2]]),'root')
                result.append(dict(src=src,k=k,sourceW=name(g[p[1]]),b=name(g[p[2]]),dist=mean(count),near=near,conflict=count[x]/sum(count),critical=mean(d['critical']),attack=mean(d['black'])))
        require(len(result)==64,'8x8')
        plans[name(w)]=sorted(result,key=lambda r:(-r['dist'],r['near'],r['conflict'],-r['attack'],-r['critical'],r['k'],r['src']))
    require(len(plans)==27,'27 representatives')
    tr.write(DATA/'ranks79.json',plans)
    for w,options in plans.items():
        r=options[0];s=next(t for t in options if t['b']=='I7')
        print(w,r['src'],r['k'],r['b'],round(r['dist'],3),round(r['near']*100,3),'I7',s['src'],s['k'],round(s['dist'],3))
    return roots,plans
if __name__=='__main__':rank()
