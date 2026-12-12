from quiet78.g11.search import *
from quiet78.g11.analyze import holes
def candidates(name,cap):
 return {h:z for h,z in read(BASE/(name+'.json.gz')).items() if z['misses']<=cap}
if __name__=='__main__':
 src=sys.argv[1]
 cutoff,d,cap,prep,width,mode,skip=map(int,sys.argv[2:9]);tag=sys.argv[9]
 seen={h for f in BASE.glob('rw*.json.gz')for h,t,s in read(f) if t}
 jobs={};n=0
 for h,z in sorted(candidates(src,cutoff).items(),key=lambda r:r[1]['misses']):
  for w in holes(z):
   q=bytes.fromhex(h)+bytes([w]);k=colored(q)
   if q.hex() in seen:continue
   jobs[k]=(q,d,cap,prep,width,mode,-1,skip)
 run(list(jobs.values()),tag)
