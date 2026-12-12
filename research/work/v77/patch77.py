from orient import *
from improve import raw
from checklocks import guard
def failed():
    todo={}
    for fn in sorted(OUT.glob('pass-*.json.gz'))+[OUT/'newtriangle.json.gz',OUT/'broad.json.gz']:
        for h,t,c in read(fn):
            q=bytes.fromhex(h)
            if not t or not guard(q,t):todo.setdefault(canon(q)[0],q)
    for h,t in read(OUT/'triangle.json.gz').items():
        if not t:
            q=bytes.fromhex(h)
            todo.setdefault(canon(q)[0],q)
    return list(todo.values())
def refine(q):
    cost=0;n=0
    for d,cap,s,width,skip in [(19,540000,8,4,0),(19,2000000,10,6,0)]:
        t,r=raw(q,d,cap,s,width=width,skip=skip)
        cost+=r['ticks'];n+=r['reused']
        if t and guard(q,t):return q.hex(),t,cost,n,r
        if not r['cutoff'] and r['ticks']<500 and r['attempts']<width:break
    return q.hex(),None,cost,n,r
def work(n):
    qs=failed()
    start=time.monotonic();print('jobs',len(qs),Counter(map(group,qs)),flush=True)
    with mp.get_context('fork').Pool(n)as pool:
        out=[]
        for r in pool.imap_unordered(refine,qs):
            out.append(r)
            if len(out)%200==0:print(len(out),sum(bool(x[1])for x in out),round(time.monotonic()-start,1),flush=True)
    dump(OUT/'patch1.json.gz',out)
    print('solved',sum(bool(x[1])for x in out),sum(x[3]for x in out),time.monotonic()-start,flush=True)
if __name__=='__main__':work(int(sys.argv[1]))
