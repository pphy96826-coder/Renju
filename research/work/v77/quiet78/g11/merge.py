from quiet78.g11.analyze import *
from long78.split import cut

def merge(b,guide,exceptions):
 out=[];idx={}
 def attach(t):
  ids=[]
  for row in t:
   new=row[:3]
   if len(row)>3:
    new.append(ids[row[3]])
    for w,v in zip(row[4::2],row[5::2]):new.extend([w,ids[v]])
   key=tuple(new)
   if key not in idx:idx[key]=len(out);out.append(new)
   ids.append(idx[key])
  return ids[-1]
 i=attach(guide)
 row=[b,guide[-1][1]+2,-3,i]
 for w,t in sorted(exceptions.items()):
  j=attach(t)
  if i!=j:row.extend([w,j])
  row[1]=max(row[1],2+t[-1][1])
 out.append(row)
 return out
def solved():
 win={}
 for path in sorted(BASE.glob('rw*.json.gz')):
  for h,t,*_ in read(path):
   if t:
    q=bytes.fromhex(h)
    win[colored(q)]=(q,t)
 return win
def allopts():
 opts={}
 for f in ('probeA','nextA','nextB','nextC','nextD','nextE','nextF','nextG','nextH'):
  path=BASE/(f+'.json.gz')
  if path.exists():
   for h,z in read(path).items():opts[bytes.fromhex(h)]=z
 return opts
def analyze():
 win=solved();pending=[]
 for a,z in sorted(allopts().items(),key=lambda x:-len(x[0])):
  if z['misses']>6:continue
  k=colored(a[:-1])
  if k in win:continue
  extras={};missing=[]
  for w,n in z['exceptions']:
   q=a+bytes([w])
   if n is None:n=win.get(colored(q),(None,None))[1]
   if n is None:missing.append(w)
   else:extras[w]=n
  if not missing:
   t=merge(a[-1],z['guide'],extras)
   if t[-1][1]+len(a)-1>35:continue
   print('closed',seq(a),len(t),t[-1][1],flush=True)
   need(guard(a[:-1],t),'lock')
   win[k]=(a[:-1],t)
  elif len(missing)<=2:pending.append((a,missing))
 return win,pending
if __name__=='__main__':
 win,pending=analyze()
 for a,m in pending:
  if colored(a[:-1])not in win:print('need',seq(a[3:]),'->',seq(m))
 dump(BASE/'bundle.json.gz',[[q.hex(),t,0]for q,t in win.values()])
