from quiet78.g9.ranked import *
def worker(job):
 q,ts=job
 for t in ts:
  if not guard(q,t):continue
  try:verify(q,token(q,t),19,must(q))
  except ValueError:continue
  return q.hex(),t,0
 return q.hex(),None,0
def transfer():
 win,_=g.load()
 ts=[t for q,t in win.values()if q[:-1]==g.own(anchor) and t[-1][1]<=19]
 with mp.get_context('fork').Pool(4)as pool:
  rows=[]
  for h,t,c in pool.imap_unordered(worker,[(q,ts)for q in locked()if colored(q)not in win]):
   print(cell(bytes.fromhex(h)[-1]),bool(t),cell(t[-1][0])if t else '-',flush=True)
   if t:rows.append([h,t,c])
  dump(g.directory/'direct07.json.gz',rows)
if __name__=='__main__':transfer()
