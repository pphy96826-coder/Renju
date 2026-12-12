from sweep46 import *
if __name__=='__main__':
    register('center')
    jobs=[(TABLE['j4']+' G5',90,4,'I4')]+[(TABLE['g4main']+' '+v,52,1,'') for v in ('A15','G11','H10','J8')]
    run(jobs,4)
