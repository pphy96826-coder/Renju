from quiet78.g11.merge import *
from quiet78.g11.search import run
def options():
 for s in ('','J8 K8 F8 G8','J8 K8 G8 F8'):
  q=pos('H8 G11 I9 J9 I8 I10 '+s)
  for b in gate(q,22):
   a=q+bytes([b]);m=reply_mask(a)
   if m is not None and m.bit_count()>1:yield a
if __name__=='__main__':
 screen(list(options()),*map(int,sys.argv[1:5]),sys.argv[5])
