from quiet78.g11.analyze import *
def candidates():
 for p in ('I8 H9 G9 H7 H6','I8 H9 G9 G7 F6','J9 I8 I10 F8 J8','J9 I8 I7 F8 J8','J9 I8 I10 G8 J8','J9 I8 I7 J8 G8','J9 I8 I7 J8 K8'):
  q=pos('H8 G11 I9 '+p)
  for b in dict.fromkeys([*lookup(q)[:3],*gate(q,11)[:11]]):
   a=q+bytes([b]);m=reply_mask(a)
   if m is not None and m.bit_count()>1:yield a
if __name__=='__main__':screen(list(candidates()),*map(int,sys.argv[1:5]),sys.argv[5])
