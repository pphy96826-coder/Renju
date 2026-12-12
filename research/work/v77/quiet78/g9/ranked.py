from quiet78.g9.two import *
g.ranks.update(report('rg9new2'))
def attempts(qs):
 for q in qs:
  for b,r,d,pv in g.ranks.get(q.hex(),[])[:3]:
   if r.startswith('+M') and int(r[2:])+len(q)<=35:yield q,b,min(int(r[2:]),35-len(q))
if __name__=='__main__':
 jobs=list(attempts(locked()))
 run(g.directory/'direct06.json.gz',[(q,d,520000,2,1,9,b,0)for q,b,d in jobs])
 g.probe('04',list(locked()),3,17,140000,36000)
