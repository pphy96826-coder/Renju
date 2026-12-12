from quiet78.g10.family import *
if __name__=='__main__':
 g=Family('G10');h=Family('H10')
 base=['I8 G8','H6 H5']
 g.probe('01',base,13,17,110000,30000)
 g.direct('01',list(g.pending(base,3)))
 h.probe('01',['F6 I9','F6 E5','E7 I9','E7 J8','E7 G6','I9 J10','I9 F6'],11,17,72000,16000)
