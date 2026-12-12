from quiet78.g11.merge import *
def acts():
 for s in ('I6 K8','I6 G12','I6 F13','K8 J8','K8 L8','I7 K8','I7 H11','F8 J8','G8 J8','G7 J10','J10 G7'):
  q=pos('H8 G11 I9 J9 I8 I10 '+s)
  for b in gate(q,13):
   a=q+bytes([b]);m=reply_mask(a)
   if m is not None and m.bit_count()>1:yield a
if __name__=='__main__':
 screen(list(acts()),*map(int,sys.argv[1:5]),sys.argv[5])
