from quiet78.g10.family import *
def pack(g,lines,tag):
 win,pending=g.load()
 selected={}
 def walk(q):
  k=colored(q)
  if k in selected:return
  if k in win:
   t=win[k][1];need(guard(q,t),'guard');selected[k]=[q.hex(),t,0]
   return
  a=q+bytes([pt(lines[seq(q[4:])])]);need(a in g.holes,'not in snapshot')
  for w in g.holes[a]:walk(a+bytes([w]))
 walk(g.p)
 rows=list(selected.values())
 with mp.get_context('fork').Pool(min(4,len(rows)))as pool:
  stats=dict(pool.imap_unordered(check,rows))
 dump(g.directory/(tag+'.json.gz'),rows)
 dump(g.directory/(tag+'.json'),dict(actions=lines,replay=stats))
 print('verified',tag,stats)
if __name__=='__main__':
 pack(Family('G10'),{'':'H6','H6 H5':'G8'},'g10i7')
