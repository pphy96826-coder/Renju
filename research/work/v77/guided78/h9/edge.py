from compact import *
from pv import run
def mirror(q,t):
    q2=start('J10 J8 K8')
    assert colored(q2)==colored(bytes(reflect(k)for k in q))
    rows=[]
    for b,d,f,*a in t:
        b=reflect(b)
        if b<0:return
        if f>=0:
            f=reflect(f)
            if f<0:return
        if f==-3:
            pairs=sorted((reflect(w),i)for w,i in zip(a[1::2],a[2::2]) if reflect(w)>=0)
            a=[a[0],*[x for pair in pairs for x in pair]]
        rows.append([b,d,f,*a])
    if test(q2,rows):return rows
if __name__=='__main__':
    q=start('G7 I7 I6');q2=start('J10 J8 K8')
    for d,c,m,p in [(19,780000,1,2),(23,1550000,5,3),(25,2550000,1,2)]:
        t,z=solve(q,d=d,cap=c,mode=m,prep=p)
        print('source',d,t[-1][:3]if t else None,z['ticks'],flush=True)
        if t:
            v=mirror(q,t)
            if v:
                print('transported',check(q2.hex(),v));dump(BASE/'mirror.json.gz',[[q2.hex(),v,z['ticks']]]);break
    else:
        pv=report('rankbase78')[q2.hex()][0][3];print(seq(pv))
        run([q2+bytes(pv[:i]) for i in range(1,len(pv),2)],'mate')
