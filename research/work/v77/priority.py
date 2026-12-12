from order import *
def patch(q):
    cost=0;trials=[];n=0
    if len(q)<=6:
        t,ticks=query(q,19,950000,14,must(q))
        cost+=ticks
        if t and guard(q,t):return q.hex(),t,cost,'direct'
    for s,cap,width,skip in [(40,1680000,5,0),(10,730000,5,5)]:
        t,z=raw(q,19,cap,s,width=width,skip=skip);cost+=z['ticks'];n+=z['reused']
        if t and guard(q,t):return q.hex(),t,cost,'extra'
        trials.append([z['first'],z['refute'],z['cutoff']])
        if z['attempts']<2 and not z['cutoff']:break
    return q.hex(),None,cost,trials
def stage(n,name,jobs):
    start=time.monotonic()
    out=[]
    with mp.get_context('fork').Pool(n)as pool:
        for r in pool.imap_unordered(patch,jobs):
            out.append(r)
            if len(out)%150==0:print(len(out),sum(bool(z[1])for z in out),time.monotonic()-start,flush=True)
    dump(OUT/('patch'+name+'.json.gz'),out)
    print('ordered',len(out),sum(bool(z[1])for z in out),round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':
    doc=report(sys.argv[1]);jobs=ordered(doc)
    print('targets',len(jobs),Counter(map(group,jobs)),flush=True)
    stage(int(sys.argv[2]),sys.argv[3],jobs)
