from follow import *
import itertools
if __name__=='__main__':
 pairs=[(39066,'E8','E9'),(39066,'E9','E8'),(39097,'E15','E14'),(39097,'E14','E15'),(39080,'B11','C11'),(39080,'C11','B11')]
 qs=[(j,cell(w),cell(b),19,3600000,8) for j,w,b in pairs]
 with mp.get_context('fork').Pool(5) as pool:
  for j,w,b,lim,cap,s,r in pool.imap_unordered(work,qs):
   print(j,cells(w),b,lim,cap,s,r['status'],r['stats']['ticks'],flush=True)
   if r.get('token'):write(HERE/('defend-'+str(j)+'-'+cells(w)+'.json.gz'),[j,w,r['token'],dict(r['stats'],lock=b,strategy=s,limit=lim,budget=cap,prepare=True)])
