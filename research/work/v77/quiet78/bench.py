from seven import *
from checklocks import guard
def sample(size=18):
    doc=read(OUT/'s22.json.gz')
    gap=[bytes.fromhex(h) for h in doc['frontier'] if len(h)==12 and group(bytes.fromhex(h)) in ('H9','G9')]
    for i in range(size):yield gap[i*len(gap)//size]
def bench(job):
    method,q,cap,width,replay,mode=job
    if method=='old':
        from improve import raw
        f=lambda:raw(q,19,cap,42,width=width)
    else:
        from quiet78 import raw
        f=lambda:raw(q,19,cap,width=width,replay=replay,mode=mode)
    now=time.perf_counter()
    n,s=f();s['us']=int((time.perf_counter()-now)*1e6)
    if n:
        now=time.perf_counter()
        assert guard(q,n)
        s['replay']=verify(q,token(q,n),19,PINS.get(colored(q),-1))
        s['verify_us']=int((time.perf_counter()-now)*1e6)
    return q.hex(),n,s
if __name__=='__main__':
    method=sys.argv[1];size,cap,width,replay,mode,n=map(int,sys.argv[2:8])
    with mp.get_context("fork").Pool(n) as pool:
        data=[]
        for h,t,s in pool.imap_unordered(bench,[(method,q,cap,width,replay,mode)for q in sample(size)]):
            data.append([h,t,s])
            print(seq(bytes.fromhex(h)),bool(t),cell(t[-1][0]) if t else '-',s,flush=True)
        print('wins',sum(bool(t)for _,t,s in data),'us',sum(s['us'] for _,t,s in data),'verify_us',sum(s.get('verify_us',0)for _,t,s in data))
        dump(HERE/'quiet78'/('-'.join(sys.argv[1:7])+'.json.gz'),data)
