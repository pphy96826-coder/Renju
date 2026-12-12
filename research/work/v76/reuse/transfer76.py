from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'v75'))
from overview import *
from kill.api import FORMAT,verify,_digest,_library,COUNTERS
import ctypes as C
from array import array
import multiprocessing as mp

def coords(t,x,y):
 if t&1:x,y=y,x
 if t&2:x=-x
 if t&4:y=-y
 return x,y
def place(t,i,x,y):
 a,b=coords(t,i%15,i//15)
 x+=a;y+=b
 return y*15+x if 0<=x<15 and 0<=y<15 else -1
def transform(rows,t,x,y):
 table=[place(t,i,x,y)for i in range(225)];z=[]
 for b,d,f,*r in rows:
  if table[b]<0:return None
  if f>=0:
   f=table[f]
   if f<0:return None
  elif f==-3:
   pairs=sorted((table[w],j)for w,j in zip(r[1::2],r[2::2])if table[w]>=0)
   r=[r[0]]+[w for p in pairs for w in p]
  z.append([table[b],d,f,*r])
 return z

def packed(rows):
 a=array('i')
 for row in rows:a.append(len(row));a.extend(row)
 return (C.c_int*len(a)).from_buffer(a)
def mk(p,rows):
 b,d=rows[-1][:2]
 tok=dict(format=FORMAT,p=p.hex(),b=b,d=d,nodes=rows)
 tok['sha256']=_digest(tok);verify(p,tok,19);return tok

def apply(j):
 lib=_library()
 outs=[];todo=missing[j];p=ps[j]
 cn=(C.c_uint64*len(COUNTERS))()
 seen=set();tries=0
 for rank,src,rows in options[j]:
  h=repr(rows)
  if h in seen:continue
  seen.add(h)
  root=rows[-1][0]
  if root in p:continue
  data=packed(rows)
  for w in list(bits(todo)):
   if w==root:continue
   q=p+bytes([w])
   tries+=1
   if lib.replay75(q,len(q),19,-1,data,len(data),cn):
    outs.append((j,w,mk(q,rows),src,rank));todo^=1<<w
  if not todo:break
 return j,outs,len(seen),tries

def build():
 book=defaultdict(dict)
 for j,t in donors():
  p=bytes.fromhex(t['p']);book[bytes(sorted(p[::2]))][repr(t['nodes'])]=p,t['nodes']
 idx=defaultdict(list)
 for j,p in ps.items():
  if j==39504:continue
  b=sorted(p[::2])
  for r in range(8):
   x,y=coords(r,112%15,112//15)
   for w in b:
    u,v=w%15-x,w//15-y
    import itertools
    # Inverse over an arbitrary matching subset of Black stones.
    inv={}
    for m in b:
     dx,dy=m%15-u,m//15-v
     if r&2:dx=-dx
     if r&4:dy=-dy
     if r&1:dx,dy=dy,dx
     if 0<=dx<15 and 0<=dy<15:inv[m]=dy*15+dx
    zs=sorted(set(inv.values())-{112})
    for n in range(2,len(zs)+1):
     for c in itertools.combinations(zs,n):
      sk=bytes(sorted((*c,112)))
      if sk not in book:continue
      for src,rows in book[sk].values():
       if rows[-1][1]>34-len(p):continue
       overlap=sum(place(r,i,u,v)in set(p[1::2]) for i in src[1::2])
       rank=(len(b)-len(sk),-overlap,rows[-1][1])
       idx[j].append((rank,(src.hex(),r,u,v),rows))
  idx[j].sort(key=lambda zl:zl[0])
  idx[j]=[(rank,src,k)for rank,src,rows in idx[j][:160]if (k:=transform(rows,*src[1:]))]
 return idx
if __name__=='__main__':
 t=time.monotonic();options=build();print('index',sum(map(len,options.values())),time.monotonic()-t,flush=True)
 out=[];counts=Counter()
 with mp.get_context('fork').Pool(5)as pool:
  for j,hits,n,tested in pool.imap_unordered(apply,sorted(ps,key=lambda k:-missing[k].bit_count())):
   print(j,len(hits),'of',missing[j].bit_count(),'patterns',n,'checks',tested,round(time.monotonic()-t,2),flush=True)
   out.extend(hits);counts.update(test=tested,n=n)
   if hits:write(D/'results.json.gz',[u[:3]for u in out]);write(D/'meta.json.gz',[u[:2]+u[3:]for u in out])
 print('summary',len(out),counts)
