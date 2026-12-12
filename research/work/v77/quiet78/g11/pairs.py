from quiet78.g11.search import *
def tasks(maxgap=2):
 seen=set()
 for r in roots():
  base=find(r,maxgap-1)
  for k,q in find(r,maxgap).items():
   if k not in base and k not in seen and len(q)>=8:
    seen.add(k)
    yield q
if __name__=='__main__':
 limit,cap,prep,width,mode,gap=map(int,sys.argv[1:7])
 todo=list(tasks(gap))
 # Exclude old positives.
 seen={h for p in BASE.glob('pairs*.json.gz')for h,t,s in read(p) if t}
 run([(q,limit,cap,prep,width,mode,-1,0)for q in todo if q.hex()not in seen],sys.argv[7])
