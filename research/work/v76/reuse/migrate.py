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
 seed=read(D/'seeds.json.gz');by=defaultdict(list)
 order=[(37922, 113), (37923, 129), (37922, 129), (37922, 142), (37923, 142), (37934, 127), (37923, 111), (37934, 114), (37934, 143), (37934, 100), (39066, 82), (38238, 127), (38238, 156), (39066, 130), (39066, 126), (39097, 126), (39097, 97), (39097, 82), (39097, 142), (37598, 97), (37598, 143), (37598, 99), (37598, 82)]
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
   if i%10==0:print(i,len(out),round(time.monotonic()-start,2),flush=True);write(D/'more.json.gz',out)
 write(D/'more.json.gz',out)
 print('done',Counter(j for j,w,t in out),len(out),time.monotonic()-start)
