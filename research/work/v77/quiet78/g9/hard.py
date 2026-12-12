from quiet78.g9.h5 import *
def remaining():
 win,_=g.load()
 return [q for q in get16() if colored(q)not in win]
def leftovers():
 win,pending=g.load()
 for a,ws in pending.items():
  if a[-1]==pt('H5') and a[:-1]in remaining()and len(ws)<=4:
   for w in ws:yield a+bytes([w])
if __name__=='__main__':
 qs=remaining()
 jobs=[(q,19,680000,2,1,9,pt('H5'),0)for q in qs if cell(q[-1])not in ('E10','H6')]
 run(g.directory/'direct15.json.gz',jobs)
 g.direct('16',list(leftovers()),cap=640000,mode=9)
 rows=[(q,d,710000,2,1,9,b,0)for q in remaining()if cell(q[-1])not in ('E10','H6')for b in [pt('H5')]for d in (21,)]
 run(g.directory/'direct17.json.gz',rows)
 bundle('phase1',get16())
