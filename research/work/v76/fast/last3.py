from follow import *
if __name__=='__main__':
 qs=[(j,cell(key),-1,19,6000000,s) for s in (14,11) for j,key in ((39066,'G6'),(39476,'B11'),(39477,'I11'))]
 with mp.get_context('fork').Pool(6) as pool:
  for j,w,b,lim,cap,s,r in pool.imap_unordered(work,qs):
   print(j,cells(w),b,lim,cap,s,r['status'],r['stats']['ticks'],flush=True)
   if r.get('token'):write(HERE/(str(j)+'-'+cells(w)+'-'+str(b)+'.json.gz'),[j,w,r['token']])
