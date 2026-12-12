import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from speed import *
from fast.quiet import prepare
HERE=Path(__file__).resolve().parent
def worker(t):
 j,w,b,lim,budget,s=t
 p=E[j][0]+bytes([w])
 try:r=prepare(p,lim,budget,b,s)
 except ValueError:return [j,w,b,None,{}]
 return [j,w,b,r.get('token'),r.get('stats')]
def maybe(j,w):
 p=E[j][0]+bytes([w])
 return sorted(bits(area(p)),key=lambda b:(-sum(abs(x%15-b%15)==abs(x//15-b//15) or x%15==b%15 or x//15==b//15 for x in p[::2]),abs(b%15-7)+abs(b//15-7)))
if __name__=='__main__':
 pairs=[(39463,cell('C13')),(39486,cell('E14'))]
 tasks=[(j,w,maybe(j,w)[i],19,360000,8)for i in range(34)for j,w in pairs]
 with mp.get_context('fork').Pool(6) as pool:
  for j,w,b,t,s in pool.imap_unordered(worker,tasks):
   print(j,cells(w),cells(b),bool(t),s.get('ticks'),flush=True)
   if t:write(HERE/(str(j)+'-'+cells(w)+'-'+cells(b)+'.json.gz'),[j,w,t])
