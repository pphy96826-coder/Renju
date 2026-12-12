from follow import *
if __name__=='__main__':
 qs=[(39476,cell('C11'),cell(b),19,5500000,s)for s,b in [(8,'B11'),(10,'D11'),(12,'D11')]]
 with mp.get_context('fork').Pool(3) as pool:
  for j,w,b,lim,cap,s,r in pool.imap_unordered(work,qs):
   print(j,cells(w),cells(b),lim,cap,s,r['status'],r['stats']['ticks'],flush=True)
   if r.get('token'):
    z=[j,w,r['token'],dict(r['stats'],lock=b,strategy=s,limit=lim,budget=cap,prepare=True)]
    write(HERE/('finish-'+str(j)+'-'+cells(b)+'-'+str(s)+'.json.gz'),z)
