from target import *
from explore import probes
def sample(x):
    q,round=x
    steps=0
    for d,c,s in ((17,60000,9),(19,210000,12))if round==0 else ((19,1200000,13),):
        t,z=query(q,d,c,s);steps+=z
        if t:return [q.hex(),t,steps]
    if round:
        for d,cap,prep,mode in [(21,290000,1,1),(23,780000,2,4)]:
            t,z=solve(q,d=d,cap=cap,prep=prep,mode=mode)
            steps+=z['ticks']
            if t:return [q.hex(),t,steps]
    return [q.hex(),None,steps]
def runbatch(pool,acts,name,first=True,n=18):
    paths=[];by={};stats=Counter()
    for a in acts:
        m=reply_mask(a)
        if m is None:continue
        l=list(bits(m))
        if first:
            pr=probes(a,l)
            l=list(dict.fromkeys([*pr,*[v for v in pos('G10 K8 I8 G8 I10 H10 K9 G9 I9 K7 I7 H6 J10 J9 J7 F9 H7')if v in l]]))[:n]
        by[a]=l;paths.extend(a+bytes([v]) for v in l)
    t0=time.monotonic();rows=[];todo=[]
    print(name,len(paths),'start',flush=True)
    for i,z in enumerate(pool.imap_unordered(sample,[(q,0)for q in paths],chunksize=2),1):
        if z[1]:rows.append(z)
        else:todo.append(bytes.fromhex(z[0]))
    print('short',len(todo),'misses',round(time.monotonic()-t0,2),flush=True)
    failed=defaultdict(list)
    for i,z in enumerate(pool.imap_unordered(sample,[(q,1)for q in todo]),1):
        rows.append(z)
        if not z[1]:
            q=bytes.fromhex(z[0]);failed[q[:-1]].append(q[-1])
        if i%40==0:print('long',i,'of',len(todo),round(time.monotonic()-t0,2),flush=True)
    dump(D/(name+'.json.gz'),rows)
    print('done',round(time.monotonic()-t0,2),flush=True)
    for a,ws in by.items():print(seq(a[3:]),len(ws),len(failed[a]),seq(sorted(failed[a])),flush=True)
if __name__=='__main__':
    acts=[p(z)+bytes([b])for z,pts in [('H10','J9 K9 H6 J6 J7 I10'),('J9','H6 H9 J6 K7 K9 G8')]for b in pos(pts)]
    with mp.get_context('fork').Pool(3)as pool:runbatch(pool,acts,'probe',True)
