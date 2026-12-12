from mend import *
from repair import rework
def repair_all(n,source):
    work,leaves,holes=roots(n)
    d={}
    for q in holes:d[colored(mkey(q))]=q
    results=[]
    for h,t,c in read(source):
        p=bytes.fromhex(h);r=p if t else p[:-1]
        q=d.get(colored(r))
        if q is None:continue
        print(seq(q[7:]),seq(r[7:]),len(t)if t else 'action '+cell(p[-1]))
        if t:
            print('offboard',[cell(b) for b,*_ in t if reflect(b)<0],t[-1][:4])
            try:u=rotated(t,q)
            except ValueError:continue
            try:v=rework(q,u)
            except ValueError:continue
            if v:
                print('success',seq(q));results.append([q.hex(),v,0]);dump(BASE/(n+'-secondary.json.gz'),results)
    print('completed',len(results),len(holes))
if __name__=='__main__':repair_all('active'+sys.argv[1],OUT/('x'+sys.argv[2]+'full.json.gz'))
