from quiet78.g11.routes import *
def worker(job):
 q,limit,cap,prep,width,mode,lock,skip=job
 tm=time.monotonic()
 t,s=deep(q,min(limit,35-len(q)),cap,lock=lock,prep=prep,width=width,mode=mode,quiet=8,replay=780000,skip=skip)
 s['ms']=round((time.monotonic()-tm)*1e3)
 if t:
  need(guard(q,t),'lock')
  if t[-1][1]<=19:s['replay']=verify(q,token(q,t),19,must(q))
 return q.hex(),t,s
def run(jobs,name):
 rows=[]
 with mp.get_context('fork').Pool(4)as pool:
  for h,t,s in pool.imap_unordered(worker,jobs):
   q=bytes.fromhex(h)
   print(seq(q), bool(t), t[-1][:3]if t else '-', s['ticks'],cell(s['first']),s['refute'],s['attempts'],s['ms'],flush=True)
   rows.append([h,t,s])
   if t:dump(BASE/(name+'.json.gz'),rows)
 dump(BASE/(name+'.json.gz'),rows)
if __name__=='__main__':
 l,cap,prep,width,mode,skip=map(int,sys.argv[1:7])
 qs=[q for q in roots()for q in list(find(q).values())[::-1]]
 run([(q,l,cap,prep,width,mode,-1,skip)for q in qs],sys.argv[7])
