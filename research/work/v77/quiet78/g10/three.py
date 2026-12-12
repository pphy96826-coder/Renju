from quiet78.g10.family import *
if __name__=='__main__':
 g=Family('G10');h=Family('H10')
 prefix=['I8 G8 G6 F5 H9 H10','I8 G8 H6 H5 G6 F5','H6 H5 G7 F6 F8 E9','H6 H5 G7 I5 I9 J10','H6 H5 G8 F8 I6 F9','H6 H5 G8 F8 I6 J5']
 g.probe('03',prefix,10,17,70000,20000)
 h.probe('02',['F6 I9 E7 G11','F6 I9 E7 J8','F6 E5 G6 G9','F6 E5 G9 F10','F6 I9 E5 D4'],11,17,72000,22000)
 jobs=[q for q in g.pending(['H6 H5 G7 F6','H6 H5 G7 I5'],1)]
 g.direct('03',jobs+list(g.pending(prefix,1)),cap=580000,mode=11)
