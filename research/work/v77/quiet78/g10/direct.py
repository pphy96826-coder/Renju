from quiet78.g11.search import worker
from quiet78.g11.merge import *
from quiet78.g11.finalcheck import check
def run(name,jobs):
 rows=[]
 with mp.get_context('fork').Pool(4)as pool:
  for h,t,s in pool.imap_unordered(worker,jobs):
   print(seq(bytes.fromhex(h)),cell(s['first']),bool(t),t[-1][1]if t else '-',s['ticks'],s['refute'],flush=True)
   if t:rows.append([h,t,s['ticks']])
 dump(name,rows)
if __name__=='__main__':
 jobs=[]
 for s,bs in [('I8 G8','G6 H6'),('H6 H5','G7 G8'),('H6 H5 G7 F6','I8 F8')]:
  q=pos('H8 G10 H7 I7 '+s)
  for b in pos(bs):
   for d,p,m in [(19,1,5),(23,2,9)]:jobs.append((q,d,1350000,p,1,m,b,0))
 run(HERE/'quiet78/g10/direct0.json.gz',jobs)
