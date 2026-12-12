from map47 import *
def one(pair):
    k,w=pair;q=MAPS[k]+bytes([w])
    if not go() or load47(q):return
    errors=collections.Counter();n=0;start=time.monotonic()
    for old,t in templates[k]:
        try:
            u=fit(q,t)
            n=save47(q,u,'direct '+k+' '+co(old));break
        except ValueError as exc:errors[str(exc)]+=1
        if time.monotonic()-start>1.8:break
    if not n:
        b=Batch();C.init()
        try:
            u=Flow(b,bank[k]).run(q,1.3)
            if u:
                try:n=save47(q,u,'adapted '+k)
                except ValueError as exc:errors[str(exc)]+=1
        finally:b.close();C.judge.close()
    atomic(folder/(q.hex()+'.json'),dict(q=seq(q),n=n,seconds=time.monotonic()-start,errors=dict(errors)))
    return int(n>0)
if __name__=='__main__':
    ready();templates={};bank={};tasks=[]
    for k in sys.argv[3:]:
        row=getmap(k);a=MAPS[k];t=collections.defaultdict(lambda:collections.defaultdict(set))
        data=[]
        def visit(p,u):
            if 'subs' not in u:return
            b=u['black'];key=bytes(sorted(p[::2]));t[key][b].update(tuple(line) for line,m in u['groups'])
            for w,c in u['subs'].items():visit(p+bytes([b,int(w)]),c)
        for w in row['points']:
            q=a+bytes([w]);u=load47(q)
            if u and 'subs' in u:
                visit(q,u);data.append((len(compile_doc(q,u)['nodes']),w,u))
            elif not u:tasks.append((k,w))
        bank[k]={b:{m:list(v) for m,v in options.items()} for b,options in t.items()}
        templates[k]=[(w,u) for n,w,u in sorted(data)[:6]]
        print('DONORS',k,[(co(w),n) for n,w,u in sorted(data)[:6]])
    folder=HOME47/sys.argv[1];folder.mkdir(exist_ok=False)
    tasks.sort(key=lambda x:V.rate(x[1],MAPS[x[0]]),reverse=True)
    n=0;start=time.monotonic()
    with mp.get_context('fork').Pool(int(sys.argv[2]),maxtasksperchild=12) as pool:
        for i,v in enumerate(pool.imap_unordered(one,tasks,chunksize=1),1):
            n+=int(bool(v))
            if i%36==0 or i==len(tasks):print('STEP',i,n,round(time.monotonic()-start,3))
    for k in templates:
        m,n,c=gaps(k);print('END',k,n,c,seq(bytes(m[:20])))


