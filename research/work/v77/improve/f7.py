from improve import *
from checklocks import guard
P=bytes(map(pt,'H8 G9 G7 I9 F7'.split()))
W=[bytes.fromhex(h)for h in read(OUT/'s2.json.gz')['frontier']if bytes.fromhex(h)[:-1]==P]
def trial(job):
    q,k,b,cap,s=job
    t,rec=raw(q,19,cap,s,b,width=1,skip=k)
    return [q.hex(),t,rec,k]
def attempt(jobs,kind,threads=4):
    out=[]
    with mp.get_context('fork').Pool(threads)as pool:
        for h,t,r,k in pool.imap_unordered(trial,jobs):
            out.append([h,t,r,k])
            print(cell(bytes.fromhex(h)[-1]),k,cell(r['first'])if r['first']>=0 else '-',r['ticks'],cell(r['refute'])if 0<=r['refute']<225 else '*',bool(t),flush=True)
    dump(BASE/(kind+'.json.gz'),out)
def sample():
    for i in range(6,17):
        for w in ('K13','F12','I10','I5','F5'):
            yield P+bytes([pt(w)]),i,-1,96000,10
if __name__=='__main__':attempt(sample(),'f7')
