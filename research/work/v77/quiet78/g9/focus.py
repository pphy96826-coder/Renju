from quiet78.g9.shared import *
latest=report('coh009')
g.holes={bytes.fromhex(h):w for h,w in latest['gaps'].items() if bytes.fromhex(h).startswith(g.a)}
g.ranks.update(report('rends78'))
def get16():
 a=target('I6')
 return [a+bytes([w])for w in g.holes[a]]
def qkey(q):return seq(q[10:])
def routes(q):
 return {a:ws for a,ws in g.holes.items()if colored(a[:-1])==colored(q)}
if __name__=='__main__':
 ps=get16()
 g.probe('08',[g.own('I8 H7 I7'),*ps],8,15,56000,15000)
 jobs1=[(g.own('I8 H7 I7'),19,560000,2,1,9,b,0)for b in gate(g.own('I8 H7 I7'),10)]
 run(g.directory/'direct12.json.gz',jobs1)
 g.direct('13',ps,d=19,cap=410000,mode=11)
