"""Retry the small remainder after strategy projection, never trust a failed probe."""
from cover import *
def retry(task):
    j,w,b,v,n=task
    q=E[j][0]+bytes([w,b,v]);ticks=0
    for limit,s,budget in ((17,10,min(n,250000)),(19,13,n),(19,16,n)):
        z=fast.search(q,limit,budget,strategy=s)
        ticks+=z['stats']['ticks']
        if z.get('token'):return j,w,b,v,z['token'],ticks
    return j,w,b,v,None,ticks

def run(n,cap,budget,path):
    jobs=[];solved={(j,w) for j,w,*_ in read(ROOT/'full.json.gz')}
    for j,w,b,t,h,s in read(ROOT/'project.json.gz'):
        if (j,w)in solved:continue
        if s['remaining']>cap:continue
        for v in bits(int(h,16)):jobs.append((j,w,b,v,budget))
    jobs.sort(key=lambda task:task[0]in (37934,38238))
    ticks=0
    with mp.get_context('fork').Pool(n)as pool:
        out=[]
        for j,w,b,v,t,cost in pool.imap_unordered(retry,jobs):
            ticks+=cost
            print(j,cells(w),cells(b),cells(v),t and t['d'],cost,flush=True)
            out.append([j,w,b,v,t])
    print(len(out),sum(bool(r[4])for r in out),ticks)
    write(ROOT/path,out)
if __name__=='__main__':run(*map(int,sys.argv[1:4]),sys.argv[4])
