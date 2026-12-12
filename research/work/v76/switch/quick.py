"""Revisit residual moves in projected branches, reducing the horizon before extending it."""
from cover import *
def quick(task):
    j,w,b,v,n=task
    q=E[j][0]+bytes([w,b,v])
    z=fast.search(q,17,n,strategy=10)
    return j,w,b,v,z.get('token'),z['stats']['ticks']

def run(n,budget,path):
    jobs=[]
    for j,w,b,t,h,s in read(ROOT/'project.json.gz'):
        if j not in {39065,39066,39095,39097,39144,37934,38238}:continue
        if s['remaining']<=3:continue
        if j in (37934,38238) and s['remaining']<6:continue
        for v in bits(int(h,16)):jobs.append((j,w,b,v,budget))
    ticks=0
    with mp.get_context('fork').Pool(n)as pool:
        out=[]
        for j,w,b,v,t,cost in pool.imap_unordered(quick,jobs):
            ticks+=cost
            print(j,cells(w),cells(b),cells(v),t and t['d'],cost,flush=True)
            out.append([j,w,b,v,t])
    print(len(out),sum(bool(r[4])for r in out),ticks)
    write(ROOT/path,out)
if __name__=='__main__':run(*map(int,sys.argv[1:3]),sys.argv[3])
