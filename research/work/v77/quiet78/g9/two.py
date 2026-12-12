from quiet78.g9.core import *
anchor='I8 F8 I7 I6 F9 H9'
g=G9()
def locked():
 for w in g.holes[g.own(anchor)]:
  yield g.own(anchor)+bytes([w])
def related(a):
 for p,ws in g.holes.items():
  if colored(p[:-1])==colored(a):
   for w in ws:yield p+bytes([w])
if __name__=='__main__':
 qs=list(locked())
 g.probe('02',qs,9,15,48000,11000)
 g.direct('02',qs,cap=480000,mode=11)
 g.direct('03',[z for q in qs for z in related(q)],cap=460000,mode=11)
