from transfer76 import *
from kill.api import _library
def job(pack):
 j,ws,tok=pack;lib=_library();cn=(C.c_uint64*len(COUNTERS))()
 pack=[(packed(t['nodes']),t['nodes'])for t in tok]
 out=[];p=ps[j]
 for w in ws:
  q=p+bytes([w])
  for data,rows in pack:
   if lib.replay75(q,len(q),19,-1,data,len(data),cn):
    out.append((j,w,mk(q,rows)));break
 return out
if __name__=='__main__':
 seed=read(D/'only.json.gz');by=defaultdict(list)
 order=[(39095, 113), (39095, 126)]
 seed.sort(key=lambda a:order.index((a[0],a[2]['b']))if (a[0],a[2]['b']) in order else len(order))
 for j,w,t in seed:by[j].append(t)
 jobs=[]
 for j,a in by.items():
  ws=list(bits(missing[j]))
  for i in range(0,len(ws),8):jobs.append((j,ws[i:i+8],a))
 out=[];start=time.monotonic()
 with mp.get_context('fork').Pool(5)as pool:
  for i,z in enumerate(pool.imap_unordered(job,jobs),1):
   out.extend(z)
   if i%10==0:print(i,len(out),round(time.monotonic()-start,2),flush=True);write(D/'extra.json.gz',out)
 write(D/'extra.json.gz',out)
 print('done',Counter(j for j,w,t in out),len(out),time.monotonic()-start)
