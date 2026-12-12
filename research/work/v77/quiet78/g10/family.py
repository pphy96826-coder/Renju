from quiet78.g10.direct import *
from quiet78.g11.search import worker
REPORT=report('apply787')
RANKS=report('rankst78f')
class Family:
 def __init__(self,g):
  self.g=g;self.directory=HERE/'quiet78'/g.lower()
  self.p=pos({'G10':'H8 G10 H7 I7','H10':'H8 H10 G7 F8'}[g])
  self.holes={bytes.fromhex(h):v for h,v in REPORT['gaps'].items()if h.startswith(self.p.hex())}
 def q(self,s):return self.p+pos(s)
 def rank(self,q):
  return [b for b,*_ in RANKS.get(q.hex(),[])]
 def candidate(self,prefixes,n=9):
  for s in prefixes:
   q=self.q(s)if type(s)==str else s
   for b in dict.fromkeys([*self.rank(q)[:4],*lookup(q)[:3],*gate(q,n)[:n]]):
    a=q+bytes([b]);m=reply_mask(a)
    if m is not None:yield a,m
 def probe(self,tag,prefixes,n=9,d=17,cap=75000,child=18000,prep=0):
  jobs=[];db={}
  for a,m in self.candidate(prefixes,n):
   x=completions(mask(a[::2]),mask(a[1::2]))
   if m.bit_count()==1 and x==m:
    w=next(iter(bits(m)))
    db[a.hex()]={'force':w,'misses':1,'exceptions':[[w,None]],'cost':0}
   elif m.bit_count()>1:jobs.append((a,d,cap,child,prep))
  with mp.get_context('fork').Pool(4)as pool:
   for h,z in pool.imap_unordered(exam,jobs):
    if not z:continue
    db[h]=z
    if z['misses']<=4:print('probe',seq(bytes.fromhex(h)[4:]),z['misses'],seq(holes(z)),z['cost'],flush=True)
  dump(self.directory/('opts'+tag+'.json.gz'),db)
 def load(self):
  opts={};win={}
  for file in sorted(self.directory.glob('opts*.json.gz')):
   for h,z in read(file).items():
    a=bytes.fromhex(h)
    if a not in opts or (z['misses'],z['cost'])< (opts[a]['misses'],opts[a]['cost']):opts[a]=z
  for file in sorted(self.directory.glob('direct*.json.gz')):
   for h,t,*_ in read(file):
    if not t:continue
    q=bytes.fromhex(h);k=colored(q)
    if k not in win or t[-1][1]<win[k][1][-1][1]:win[k]=(q,t)
  pending={}
  for a,z in sorted(opts.items(),key=lambda x:-len(x[0])):
   q=a[:-1];b=a[-1];k=colored(q)
   if k in win:continue
   extras={};missing=[]
   for w,n in z['exceptions']:
    v=a+bytes([w])
    if not n:n=win.get(colored(v),(None,None))[1]
    if n:extras[w]=n
    else:missing.append(w)
   if missing:pending[a]=missing;continue
   if 'force'in z:
    w=z['force'];sub=extras[w];t=sub+[[b,sub[-1][1]+2,w,len(sub)-1]]
   else:t=merge(b,z['guide'],extras)
   if len(q)+t[-1][1]<=35 and guard(q,t):win[k]=(q,t)
  return win,{a:v for a,v in pending.items()if colored(a[:-1])not in win}
 def report(self):
  win,pending=self.load();print('wins',len(win),'pending',len(pending))
  for q,t in sorted(win.values(),key=lambda x:len(x[0])):
   print('ok',seq(q[4:]),'->',cell(t[-1][0]),t[-1][1])
  for a,ws in self.holes.items():
   if len(a)!=5:continue
   missing=[w for w in ws if colored(a+bytes([w]))not in win]
   print('root',cell(a[-1]),len(ws),'->',len(missing),seq(missing[:6]))
  for a,ws in sorted(pending.items(),key=lambda x:(len(x[0]),len(x[1]))):
   if len(ws)<=2:print('need',seq(a[4:]),'->',seq(ws))
 def direct(self,tag,qs,d=19,cap=650000,prep=2,mode=9,width=7):
  win,_=self.load()
  jobs={}
  for q in qs:
   k=colored(q)
   if k not in win:jobs[k]=(q,d,cap,prep,width,mode,-1,0)
  run(self.directory/('direct'+tag+'.json.gz'),list(jobs.values()))
 def pending(self,prefixes=None,limit=2):
  win,pending=self.load()
  for a,ws in pending.items():
   if prefixes and seq(a[4:-1]) not in prefixes:continue
   if len(ws)<=limit:
    for w in ws:yield a+bytes([w])
 def export(self,b):
  win,_=self.load()
  a=self.p+bytes([pt(b)])
  out=[]
  for w in self.holes[a]:
   q=a+bytes([w]);t=win[colored(q)][1];out.append([q.hex(),t,0])
  with mp.get_context('fork').Pool(min(4,len(out)))as pool:
   stats=dict(pool.imap_unordered(check,out))
  dump(self.directory/('verified-'+b+'.json.gz'),out)
  dump(self.directory/('receipt-'+b+'.json'),stats)
  print('VERIFIED',b,stats)
if __name__=='__main__':Family(sys.argv[1]).report()
