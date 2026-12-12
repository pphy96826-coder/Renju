from quiet78.g11.merge import *
from quiet78.g11.search import run
def tasks():
 for suffix in ['K8 J8 J7 J10','K8 J8 J7 J11','K8 J8 J7 I7','K8 J8 G7 J10','K8 J8 G7 F6','K8 J8 J10 K11','K8 J8 J10 G7','I6 K8','I6 K8 I7 I5','I6 K8 I5 I7']:
  yield pos('H8 G11 I9 J9 I8 I10 '+suffix)
if __name__=='__main__':
 if sys.argv[1]=='screen':
  out=[]
  for q in tasks():
   for b in gate(q,14):
    a=q+bytes([b]);m=reply_mask(a)
    if m is not None and m.bit_count()>1:out.append(a)
  screen(out,*map(int,sys.argv[2:6]),sys.argv[6])
 else:
  d,cap,prep,width,mode=map(int,sys.argv[2:7])
  run([(q,d,cap,prep,width,mode,-1,0)for q in tasks()],sys.argv[7])
