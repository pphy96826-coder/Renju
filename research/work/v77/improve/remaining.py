from improve import *
from improve.diag import S
from improve.portfolio import priority
def index(name='s1',k=9):
    a=read(OUT/(name+'.json.gz'))
    profiles=[]
    for g in ('H9','G9'):
        f=[bytes.fromhex(h)for h in a['frontier'] if group(bytes.fromhex(h))==g and len(h)>=12]
        for b,n in Counter(q[:-1]for q in f).most_common(k):
            qs=[q for q in f if q[:-1]==b]
            profiles.append((b,n,qs))
    return profiles
def tryone(item):
    i,q,b,s,cap,skip=item
    u,r=raw(q,19,cap,s,b,width=1,skip=skip)
    return [i,q.hex(),u,r,skip,s]
def jobs():
    for j in range(11):
        for i,(p,n,qs) in enumerate(index()):
            q=qs[0]
            yield i,q,-1,8,85000,j
def action(fn,proc=4,dest='remain1'):
    r=[]
    with mp.get_context('fork').Pool(proc) as pool:
        for item in pool.imap_unordered(tryone,fn):
            i,h,u,s,j,st=item
            r.append(item)
            print(i,seq(bytes.fromhex(h)[-1:]),j,cell(s['first'])if s['first']>=0 else '-',s['ticks'],s['refute'],bool(u),flush=True)
    dump(BASE/(dest+'.json.gz'),r)
if __name__=='__main__':action(jobs())
