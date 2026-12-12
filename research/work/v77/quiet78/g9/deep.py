from quiet78.g9.more import *
def targets():
 win,pending=g.load()
 base=g.own(anchor)
 for a,ws in pending.items():
  if a[:-2]!=base:continue
  t=set(g.rank(a[:-1])[:3])|set(pos('H5 E9 I10 E8 G8'))
  if a[-1]not in t or len(ws)>3:continue
  for w in ws:
   q=a+bytes([w])
   f=completions(mask(q[1::2]),mask(q[::2]),False)
   if f.bit_count()==1:
    b=next(iter(bits(f)))
    g.ranks[q.hex()]=[[b,0,0,[]]]
   yield q
if __name__=='__main__':
 qs=list(targets())
 g.probe('05',qs,7,15,52000,12000)
 g.direct('09',qs,cap=470000,mode=9)
