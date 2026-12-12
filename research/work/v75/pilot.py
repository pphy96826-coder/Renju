"""Exercise all three tactical horizons on the same old E11 misses, without hiding failures."""
import multiprocessing as mp,os,time,sys
from ledger import *
from kill.api import search,verify
def score(task):
    j,w,p=task
    wins=[];attempts=[]
    for d in (9,15,19):
        z=search(p,d,50000)
        need(not z['stats'].get('resource_error'),'resource error')
        attempts.append([d,z.get('d',0),z['stats']['ticks'],int(z['stats']['cutoff'])])
        if z['status']=='WIN':wins.append(z['token'])
    if not wins:
        z=search(p,19,200000)
        need(not z['stats'].get('resource_error'),'resource error')
        attempts.append([19,z.get('d',0),z['stats']['ticks'],int(z['stats']['cutoff'])])
        if z['status']=='WIN':wins.append(z['token'])
    token=min(wins,key=lambda x:x['d']) if wins else None
    return [j,w,token,attempts,os.getpid()]
def run(n):
    f=Origin()
    jobs=[(j,w,f.parents[f.order[j]]+bytes([w]))for j,ws in cases(f).items()for w in ws]
    t=time.monotonic()
    with mp.get_context('fork').Pool(n) as pool:
        results=[]
        for r in pool.imap_unordered(score,jobs,chunksize=3):
            results.append(r)
            if len(results)%1000==0:print('pilot',len(results),round(time.monotonic()-t,2),flush=True)
    seconds=round(time.monotonic()-t,3)
    out=dict(source=SOURCE,results=sorted(results),seconds=seconds,workers=n)
    write(OUT/'pilot.json.gz',out)
    print(summarize(out))
def summarize(out):
    r=out['results']
    return dict(seconds=out['seconds'],total=len(r),tested=[sum(i<len(s)for j,w,t,s,p in r) for i in range(4)],
        wins=[sum(int(i<len(s)and s[i][1]>0)for j,w,t,s,p in r) for i in range(4)],
        work=[sum(s[i][2]for j,w,t,s,p in r if i<len(s))for i in range(4)],
        workers=len({p for j,w,t,s,p in r}),covered=sum(bool(t)for j,w,t,s,p in r))
def accept(f,out,bonus):
    expect={(j,w)for j,ws in cases(f).items()for w in ws}
    need(out['source']==SOURCE,'pilot source')
    for j,w,t,s,pid in out['results']:
        expect.remove((j,w))
        need(len(s) in (3,4) and bool(t)==any(a[1]for a in s),'pilot attempts')
        if t:
            p=f.parents[f.order[j]]+bytes([w])
            v=verify(p,t,19)
            need(v['d']==min(x[1]for x in s if x[1]),'bad depth')
            bonus[j][w]=min(bonus[j].get(w,36),v['d'])
    need(not expect,'incomplete pilot')
if __name__=='__main__':run(int(sys.argv[1]))
