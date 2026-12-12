from quiet78.g11.analyze import *
from quiet78.g11.search import run
prefixes=['I8 H9 G9 G7 F6 H7 H6','I8 H9 G9 G7 F6 H10 H11','J9 I8 I10 F8 J8 J10 G7','J9 I8 I7 F8 J8 J10 G7','J9 I8 I10 F8 J8 G7 J10','J9 I8 I7 J8 G8 K7 L6','J9 I8 I7 F8 J8 G7 J10']
def candidates():
 for p in prefixes:
  q=pos('H8 G11 I9 '+p)
  for b in dict.fromkeys([*lookup(q)[:3],*gate(q,10)[:10]]):
   a=q+bytes([b]);m=reply_mask(a)
   if m is not None:yield a,m.bit_count()
if __name__=='__main__':
 if sys.argv[1]=='screen':
  screen([a for a,n in candidates()if n>1],*map(int,sys.argv[2:6]),sys.argv[6])
 else:
  d,cap,prep,mode,n=map(int,sys.argv[2:7])
  by=Counter()
  jobs=[]
  for a,count in candidates():
   if count>1 and by[a[:-1]]>=n:continue
   by[a[:-1]]+=1
   jobs.append((a[:-1],d,cap,prep,1,mode,a[-1],0))
  run(jobs,sys.argv[7])
