from quiet78.g10.family import *
if __name__=='__main__':
 g=Family('G10');h=Family('H10')
 prefix=['I8 G8 G6 F5','I8 G8 H6 H5','H6 H5 G7 F6','H6 H5 G7 I5','H6 H5 G8 F8']
 g.probe('02',prefix,10,17,80000,26000)
 go=[q for q in g.pending(prefix,2)if q.startswith(g.q('I8 G8'))]
 g.direct('02',go)
