from reach import *
import time
N=read(OUT/'frontier.json.gz')['nodes']
ps={int(j):bytes.fromhex(p) for j,(p,s,d) in N.items() if int(s,16) and bytes.fromhex(p)[1]==64}
missing={j:int(N[str(j)][1],16)for j in ps}
def donors():
 for fn in ('sweep','deep','paired'):
  for j,ws,ts,ans,*_ in read(OUT/(fn+'.json.gz'))['results']:
   for t in ts:yield j,t
 for j,w,t,*_ in read(OUT/'pilot.json.gz')['results']:
  if t:yield j,t
