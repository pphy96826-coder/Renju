from quiet78.g9.last import *
def bundle(name,qs):
 win,_=g.load();data={}
 for q in qs:
  k=colored(q)
  if k not in win:continue
  t=win[k][1]
  if len(q)+t[-1][1]>35:continue
  data[k]=[q.hex(),t,0]
 print('length',len(data))
 if not data:return
 with mp.get_context('fork').Pool(4)as pool:
  stats={}
  for h,s in pool.imap_unordered(check,list(data.values())):
   stats[h]=dict(s);print('verified',seq(bytes.fromhex(h)[5:]),s,flush=True)
 dump(g.directory/(name+'.json.gz'),list(data.values()))
 dump(g.directory/(name+'.json'),stats)
if __name__=='__main__':bundle(sys.argv[1],list(locked()))
