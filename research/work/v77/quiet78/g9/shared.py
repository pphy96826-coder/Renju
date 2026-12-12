from quiet78.g9.package import *
key='I8 F8 F9 H9 G8'
sub=['H10 H7','E9 H6','I7 H7','E7 H7','I5 H6']
def target(s):
 return g.own(key+' '+s)
def loadranks():
 for f in sorted(OUT.glob('rg9*.json.gz')):g.ranks.update(read(f))
def show(s):
 q=target(s)
 print(s,'gate',seq(gate(q,12)),'rank',[(cell(b),r,seq(pv[:9]))for b,r,d,pv in g.ranks.get(q.hex(),[])][:3])
def runlocks(tag,ps,d=19,cap=650000,prep=2,width=4,mode=9):
 jobs=[]
 for s in ps:
  q=target(s)
  for b in list(dict.fromkeys([*g.rank(q)[:4],*gate(q,9)]))[:width]:
   if reply_mask(q+bytes((b,)))is None:continue
   jobs.append((q,d,cap,prep,1,mode,b,0))
 run(g.directory/('direct'+tag+'.json.gz'),jobs)
if __name__=='__main__':
 loadranks()
 for s in sub:show(s)
 runlocks('11',sub,d=19,cap=650000,prep=2,width=5,mode=9)
