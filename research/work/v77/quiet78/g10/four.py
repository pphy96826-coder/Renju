from quiet78.g10.family import *
if __name__=='__main__':
 g=Family('G10');h=Family('H10')
 base='I8 G8 H6 H5 G6 F5'
 prefixes=[base+' '+s for s in ('J6 I6','J6 K6','J6 I6 J8 J5','J6 I6 J8 J5 K7 I5','I6 F6','I6 J6','F6 E6','F6 I6')]
 g.probe('04',prefixes,8,17,65000,15000)
 g.direct('04',list(g.pending([base],2)),d=19,cap=730000)
 hs=['F6 E5 G6 G9','F6 E5 G9 F10','F6 I9 E7 G11','F6 I9 E7 J8']
 h.direct('04',[h.q(s)for s in hs],cap=850000)
