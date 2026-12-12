from transfer76 import *
from mass import probe
from reference import completions
from kill.api import search
import time
IDS=[39095]
def line(a,v):
 B=mask(a[::2]);W=mask(a[1::2]);chain=[]
 for b in v:
  B|=1<<b
  ends=completions(B,W)
  if ends.bit_count()>=2:
   rows=[[b,3,-1]]
   for c,w in reversed(chain):rows.append([c,2+rows[-1][1],w,len(rows)-1])
   return rows
  if not ends:return None
  chain.append((b,ends.bit_length()-1));W|=ends
def combine(b,m,d):
 rows=[];keys={}
 def intern(v):
  k=tuple(v)
  if k in keys:return keys[k]
  keys[k]=len(rows);rows.append(v);return len(rows)-1
 def merge(a):
  idx=[]
  for v in a:
   v=v.copy()
   for i in range(3,len(v),2):v[i]=idx[v[i]]
   idx.append(intern(v))
  return idx[-1]
 old=merge(d);r=[b,2+max(max(x[-1][1]for x in m.values()),d[-1][1]),-3,old]
 for w in sorted(m):
  c=merge(m[w])
  if c!=old:r.extend([w,c])
 rows.append(r)
 return rows
def task(params):
 j,b,lines,xx=params;p=ps[j]
 for x in xx:
  if x==b:continue
  q=p+bytes([x]);r=q+bytes([b]);B=mask(r[::2]);W=mask(r[1::2])
  if completions(W,B,False)or completions(B,W):continue
  pts=list(bits(ALL^mask(r)));pts.append(225);solutions={};ks={}
  for t in range(0,len(lines),8):
   V=lines[t:t+8]
   try:v=probe(r,V,pts)
   except ValueError:break
   for a,w in enumerate(pts):
    if w in solutions:continue
    for i,l in enumerate(V):
     if not v[a*len(V)+i]:continue
     if l not in ks:ks[l]=line(r+(b''if w==225 else bytes([w])),l)
     if ks[l]:solutions[w]=ks[l];break
  holes=set(pts)-set(solutions)
  print('base',b,x,len(holes),seq(holes),flush=True)
  if len(holes)>32 or 225 in holes:continue
  for w in sorted(holes):
   z=search(r+bytes([w]),15,1300000)
   if z['status']!='WIN':print('failed',b,x,cells(w),flush=True);break
   solutions[w]=z['token']['nodes']
  else:
   d=solutions.pop(225);rows=combine(b,solutions,d)
   try:tok=mk(q,rows)
   except ValueError:continue
   return [j,x,tok]
 return None
if __name__=='__main__':
 t=time.monotonic();F=Origin()
 jobs=[]
 for j in IDS:
  p=ps[j];possible=defaultdict(set);xs=defaultdict(list)
  for x in F.ranks[F.order[j]]:
   for b,k in F.choices.get(colored(p+bytes([x])),{}).items():
    possible[b].update(F.pool(k));xs[b].append(x)
  for b,vs in possible.items():
   if not vs:continue
   linepool=sorted(vs,key=lambda l:(len(l),l))
   jobs.append((j,b,linepool,[0,224]+xs[b]))
 del F
 print('jobs',len(jobs),flush=True);good=[]
 with mp.get_context('fork').Pool(5)as pool:
  for u in pool.imap(task,jobs):
   if u:
    print(u[0],u[1],u[2]['b'],u[2]['d'],round(time.monotonic()-t,2),flush=True);good.append(u);write(D/'only.json.gz',good)
 print('final',len(good),time.monotonic()-t)
