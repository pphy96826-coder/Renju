from quiet78.g9.hard import *
def q12(s):return target('I6 '+s)
def subgoals():
 return [q12(s)for s in ['G12 H5 H7','G12 H5 G10 G11 H7','G12 H5 G10','E9 H5 H7','H6 H5 I10','H6 H5 F3','E10 D11 K10','E10 D11 J9','E10 D11 E8','E10 D11 I7','E10 D11 F6','E10 D11 H6','E10 D11 F5']]
if __name__=='__main__':
 qs=subgoals()
 g.probe('10',qs,10,15,65000,17000)
 g.direct('18',qs,d=17,cap=590000,mode=11)
 g.direct('19',[q for q in qs if q not in list(leftovers())],cap=620000,mode=9)
