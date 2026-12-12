from pieces46 import *
if __name__=='__main__':
    register('routes')
    fixed=SITES['h11']+' H11 G6 F6 '
    jobs=[(fixed+v,43,1,'') for v in ['A15','G11','I6','J6']]
    jobs += [('I8 G8 I10',140,2,'I11 I7 E6 F8'),('I8 H6 H7',90,2,''),('I8 H5 I7',60,1,''),
             ('G8 H10 H7',65,1,''),('G8 E7 H7',65,1,''),('G8 I7 H7',65,1,''),
             ('G8 H6 H7 I6 G6',80,1,''),('G8 H6 H7 I6 E7',65,1,'')]
    run(jobs,5)
