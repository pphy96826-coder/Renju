from quiet78.g11.merge import *
from quiet78.g11.search import run
def goals():
 for s in ('I7 J8 G8 K7 L6 G7 F6','I10 J8 K8','I10 J8 G8','I10 G7 J10','I10 J10 G7','I10 I7 G7'):
  yield pos('H8 G11 I9 J9 I8 '+s)
def acts():
 for q in goals():
  for b in dict.fromkeys([*lookup(q)[:5],*gate(q,19)]):
   a=q+bytes([b]);m=reply_mask(a)
   if m is not None:yield a,m.bit_count()
if __name__=='__main__':
 if sys.argv[1]=='screen':
  screen([a for a,n in acts()if n>1],*map(int,sys.argv[2:6]),sys.argv[6])
 else:
  d,cap,prep,width,mode=map(int,sys.argv[2:7])
  jobs=[]
  for a,n in acts():
   if a[-1] not in gate(a[:-1],width):continue
   if len(a)>=13:jobs.append((a[:-1],d,cap,prep,1,mode,a[-1],0))
  run(jobs,sys.argv[7])
