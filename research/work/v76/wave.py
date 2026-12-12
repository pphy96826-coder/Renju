from base76 import *
def expand(x):
    j,w,donors,cap,limit=x
    q=E[j][0]+bytes([w]);trials=0
    for t in donors:
        if t['b']==w:continue
        r=bind(q,t);trials+=1
        try:verify(q,r,19)
        except ValueError:continue
        return [j,w,r,dict(reused=1,tried=trials,ticks=0)]
    if not cap:return [j,w,None,dict(tried=trials,ticks=0)]
    z=task((j,w,limit,cap,-1));z[3]['tried']=trials
    return z

def run(n):
    seeds=read(OUT/'trial.json.gz')
    cache=defaultdict(dict);known={}
    for j,w,t,s in seeds:
        known[j,w]=t
        if t:cache[j][str(t['nodes'])]=t
    jobs=[]
    for j,w in holes():
        if (j,w) in known and known[j,w] or j==39504:continue
        cap=0 if j==39095 else 3200000 if (j,w) not in known else 10500000
        jobs.append((j,w,sorted(cache[j].values(),key=lambda v:len(v['nodes'])),cap,15))
    jobs.sort(key=lambda x:-x[3])
    start=time.monotonic();stats=Counter();out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for j,w,t,s in pool.imap_unordered(expand,jobs):
            stats.update(wins=int(bool(t)),reused=s.get('reused',0),ticks=s['ticks'],tried=s.get('tried',0))
            out.append((j,w,t,s))
            if len(out)%400==0:print('wave',len(out),dict(stats),time.monotonic()-start,flush=True)
    print('first',len(out),dict(stats),time.monotonic()-start)
    write(OUT/'wave.json.gz',out)
if __name__=='__main__':run(int(sys.argv[1]))
