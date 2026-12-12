from quiet78.g9.two import *
if __name__=='__main__':
 p='I8 F8 F9 H9 '
 lines=[p+s for s in ['G8 E7 H7','G8 E9 H6','G8 I7 H7','G8 H10 H7','G8 I5 H6','I12 G8 I10','I7 I10 G8','I7 I10 I5']]
 g.probeLines('03',lines,9,17,78000,16000)
 g.direct('04',[g.own(s)for s in lines],d=19,cap=700000,mode=9)
 g.direct('05',g.needs(lines,1),d=19,cap=430000,mode=11)
