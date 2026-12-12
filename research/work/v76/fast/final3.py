from follow import *
pairs=[(39452,'H14','F12'),(39477,'D11','F11'),(39476,'C11','G11'),(39477,'D11','H7'),(39476,'C11','H7'),(39476,'C11','D11'),(39477,'D11','I9'),(39476,'C11','I9')]
if __name__=='__main__':
 qs=[(j,cell(w),cell(b),19,2400000,8)for j,w,b in pairs]
 out=[]
 with mp.get_context('fork').Pool(5) as pool:
  for j,w,b,lim,cap,s,r in pool.imap_unordered(work,qs):
   print(j,cells(w),cells(b),lim,cap,s,r['status'],r['stats']['ticks'],flush=True)
   if r.get('token'):
    z=[j,w,r['token'],dict(r['stats'],lock=b,strategy=s,limit=lim,budget=cap,prepare=True)]
    out.append(z)
    write(HERE/('final-'+str(j)+'-'+cells(b)+'.json.gz'),z)
