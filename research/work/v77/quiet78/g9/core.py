from quiet78.g10.family import *
class G9(Family):
 def __init__(self):
  self.g='G9';self.directory=HERE/'quiet78/g9';self.p=pos('H8 G9 G7 I9')
  self.a=self.p+pos('F7')
  data=report('coh002')
  self.holes={bytes.fromhex(h):z for h,z in data['gaps'].items()if h.startswith(self.a.hex())}
  self.ranks={}
  for f in sorted(OUT.glob('rank*.json.gz')):self.ranks.update(read(f))
 def rank(self,q):return [b for b,*_ in self.ranks.get(q.hex(),[])]
 def own(self,line):return self.q('F7 '+line)
 def probeLines(self,tag,lines,n=9,d=17,cap=75000,child=18000,prep=0):
  return self.probe(tag,[self.own(s)for s in lines],n,d,cap,child,prep)
 def needs(self,lines,limit=2):return list(self.pending(['F7 '+s for s in lines],limit))
 def printRank(self,query):
  for h,v in self.ranks.items():
   q=bytes.fromhex(h)
   if any(q.startswith(self.own(s))for s in query):
    print('r',seq(q[5:]),[(cell(b),r,seq(pv[:6]))for b,r,_,pv in v[:3]])
 def printPlan(self,query):
  by=defaultdict(list)
  for a,w in self.holes.items():
   if any(a.startswith(self.own(s))for s in query):by[a[:-1]].append((len(w),cell(a[-1]),seq(w[:4])))
  for q,z in by.items():
   if len(q)<=10 or min(z)[0]==1:print('g',seq(q[5:]),sorted(z)[:4])
if __name__=='__main__':
 g=G9()
 if sys.argv[1]=='report':g.report()
 else:g.printRank(sys.argv[1:]);g.printPlan(sys.argv[1:])
