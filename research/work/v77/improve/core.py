from improve.diag import *
def solve(job):
 i,b,cap,s=job
 q=bytes(map(pt,S[i].split()));t,r=raw(q,19,cap,s,pt(b))
 if t:
    dump(BASE/('hint%d_%s_%d.json.gz'%(i,b,s)),[q.hex(),t,r])
    verify(q,token(q,t),19,pt(b))
 return i,b,s,r['ticks'],r['reused'],cell(r['refute'])if r['refute']>=0 else '*',bool(t)
if __name__=='__main__':
 jobs=[(0,'G11',160000,8)]
 for i,b in ((1,'J8'),(1,'I10'),(2,'I8'),(2,'H10'),(2,'J8'),(1,'I8'),(2,'H7'),(0,'G6'),(1,'H10')):
    jobs.append((i,b,620000,8));jobs.append((i,b,610000,40))
 with mp.get_context('fork').Pool(4)as pool:
    for v in pool.imap_unordered(solve,jobs):print(*v,flush=True)
