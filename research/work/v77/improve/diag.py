from improve import *
S=['H8 H9 I9 I8 G10 A15','H8 H9 I9 G7 J10 A15','H8 G9 G7 F6 I9 A15']
def diagnose(job):
 i,j,cap,s=job
 q=bytes(map(pt,S[i].split()));t,r=raw(q,19,cap,s,width=1,skip=j)
 return i,j,cell(r['first'])if r['first']>=0 else '*',r['ticks'],r['reused'],cell(r['refute'])if r['refute']>=0 else '*',bool(t)
if __name__=='__main__':
 with mp.get_context('fork').Pool(4)as pool:
    for v in pool.imap_unordered(diagnose,[(i,j,160000,8)for j in range(24)for i in range(3)]):print(*v,flush=True)
