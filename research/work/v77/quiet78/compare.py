"""Paired local timing against improve. Each worker alternates run order."""
from quiet78.bench import *
from quiet78 import raw as current
from improve import raw as previous
def pair(z):
    i,q,width,cap,mode,prep,replay=z
    x=[]
    for name in (['old','new'] if i%2==0 else ['new','old']):
        t=time.perf_counter()
        if name=='old':
            n,s=previous(q,d=19,cap=cap,s=42,width=width)
        else:
            n,s=current(q,d=19,cap=cap,width=width,mode=mode,prep=prep,replay=replay)
        s['us']=round((time.perf_counter()-t)*1e6)
        if n:
            now=time.perf_counter()
            need(guard(q,n),'lock')
            s['replay']=verify(q,token(q,n),19,PINS.get(colored(q),-1))
            if name=='new':need(s['replay']['nodes']<=s['estimate']<=replay,'replay bound')
            s['verify_us']=round((time.perf_counter()-now)*1e6)
        x.append([name,q.hex(),n,s])
    return x
if __name__=='__main__':
    size,cap,width,mode,prep,replay,n=map(int,sys.argv[1:8])
    with mp.get_context("fork").Pool(n) as pool:
        data=[]
        for rows in pool.imap_unordered(pair,[(i,q,width,cap,mode,prep,replay)for i,q in enumerate(sample(size))]):
            data.extend(rows)
            print(seq(bytes.fromhex(rows[0][1])),[(k,cell(t[-1][0]) if t else '-',s['us'],s.get('estimate',0))for k,h,t,s in rows],flush=True)
        for method in ('old','new'):
            z=[(h,t,s)for k,h,t,s in data if k==method]
            print(method,'wins',sum(bool(t)for h,t,s in z),'us',sum(s['us']for h,t,s in z),'verify_us',sum(s.get('verify_us',0)for h,t,s in z))
        dump(HERE/'quiet78'/('pair-'+'-'.join(sys.argv[1:7])+'.json.gz'),data)
