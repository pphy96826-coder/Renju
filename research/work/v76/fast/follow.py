import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from speed import *
from fast.quiet import prepare
HERE=Path(__file__).resolve().parent
def work(t):
 j,w,b,lim,cap,s=t
 p=E[j][0]+bytes([w])
 r=prepare(p,lim,cap,b,s) if b>=0 else fast.search(p,lim,cap,b,s)
 return j,w,b,lim,cap,s,r
if __name__=='__main__':
 ps=[(j,w)for j,w,t,s in read(OUT/'last.json.gz')if j!=39504 and t==None and s['ticks']>1200000]
 qs=[(39486,cell('E14'),cell(b),19,1200000,8) for b in ['E13','E10','E15']]
 qs +=[(39463,cell('C13'),cell(b),19,1800000,8) for b in ['F10','D12','I9','J8','I6','H7']]
 qs += [(j,w,-1,19,2000000,12)for j,w in ps]
 with mp.get_context('fork').Pool(6) as pool:
  for j,w,b,lim,cap,s,r in pool.imap_unordered(work,qs):
   print(j,cells(w),b,lim,cap,s,r['status'],r['stats']['ticks'],flush=True)
   if r.get('token'):write(HERE/(str(j)+'-'+cells(w)+'-'+str(b)+'.json.gz'),[j,w,r['token']])
