from quiet78.g11.merge import *
from quiet78.g11.search import run
def qs():
 for suff in ('I7 J7','J7 I7','F7 E7','F7 I7'):
  yield pos('H8 G11 I9 I8 H9 G9 G7 F6 H7 H6 '+suff)
def act():
 for q in qs():
  for b in dict.fromkeys([*lookup(q),*gate(q,14)]):
   a=q+bytes((b,));m=reply_mask(a)
   if m is not None:yield a,m.bit_count()
if __name__=='__main__':
 screen([a for a,n in act()if n>1],15,46000,18000,0,'nextC')
 jobs=[]
 for a,n in act():
  if n==1:
   v=a+bytes(bits(reply_mask(a)))
   jobs.append((v,19,460000,1,6,3,-1,0))
 run(jobs,'rwG')
