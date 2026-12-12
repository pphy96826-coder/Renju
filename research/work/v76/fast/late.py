from follow import *
pairs=[(37923,'E15','E14'),(37923,'E14','E15'),(37922,'E12','E15')]
if __name__=='__main__':
 qs=[(j,cell(w),cell(b),19,7000000,8)for j,w,b in pairs]
 out=[]
 with mp.get_context('fork').Pool(3) as pool:
  for j,w,b,lim,cap,s,r in pool.imap_unordered(work,qs):
   print(j,cells(w),b,lim,cap,s,r['status'],r['stats']['ticks'],flush=True)
   if r.get('token'):out.append([j,w,r['token'],dict(r['stats'],lock=b,strategy=s,limit=lim,budget=cap,prepare=True)])
 if out:write(HERE/'extra5.json.gz',out)
