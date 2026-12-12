from quiet78.g9.core import *
g=G9()
if __name__=='__main__':
 lines=['I8','I7','I8 F8 I7','I8 F8 I7 I6 F9','I8 F8 F9','I8 F9 I7','I8 F8 I7 I6 F9 H9 I11','I8 F8 I7 I6 F9 E9 H6','I8 F8 I7 I6 F9 E9 I10']
 g.probeLines('01',lines,12,17,70000,24000)
 g.direct('01',[q for q in g.needs(lines[2:6],2)if len(q)<=12],cap=480000,mode=11)
