from improve.e7 import *
def runjob(job):
 q,i=job
 t,r=raw(q,19,240000,42,width=1,skip=i)
 if t:
    verify(q,token(q,t),19)
    need(guard(q,t),'lock')
 return q.hex(),t,r
if __name__=='__main__':
 qs=[bytes.fromhex(h)for h,t,c in read(BASE/'e7.json.gz')if not t and cell(bytes.fromhex(h)[-2])in ('E7','H7')]
 out=[]
 with mp.get_context('fork').Pool(3)as pool:
    for h,t,r in pool.imap_unordered(runjob,[(q,i)for i in range(14)for q in qs]):
        q=bytes.fromhex(h);out.append([h,t,r]);print(seq(q[-2:]),cell(r['first'])if r['first']>=0 else '-',bool(t),r['ticks'],r['refute'],flush=True)
 dump(BASE/'e7deep.json.gz',out)
