from pv import *
def inspect(job):
    a=job;ws=probes(a,list(bits(reply_mask(a))));rows=[]
    for w in ws:
        q=a+bytes([w]);t,c=query(q,17,23000,9)
        if not t:
            t,z=solve(q,d=21,cap=65000,mode=1,prep=1)
            c+=z['ticks']
        rows.append([q.hex(),t,c])
        if sum(not x[1]for x in rows)>=4:break
    return a,rows
def inspect_many(lines,filename,count=12):
    policy=Model();jobs=[];db=[]
    for z in lines:
        q=start(z)
        bs=list(dict.fromkeys(rank(q,policy(q),count)+gate(q,count)))
        for b in bs:
            a=q+bytes([b]);m=reply_mask(a)
            if m is not None:jobs.append(a)
    print('jobs',len(jobs),flush=True)
    with mp.get_context('fork').Pool(3)as pool:
        for a,rs in pool.imap_unordered(inspect,jobs):
            missing=[bytes.fromhex(h)[-1]for h,t,c in rs if not t];db+=rs
            if len(missing)<=2:print(seq(a[3:]),len(rs),len(missing),seq(missing),flush=True)
    dump(BASE/(filename+'.json.gz'),db)
if __name__=='__main__':inspect_many(['G7 I8 I7 J8 K8','J10 J8 I7 K7 L6','J10 J8 I7 K7 H10','G7 I8 J8 I7 I10','G7 I8 G8 I10 I7'],'alts')
