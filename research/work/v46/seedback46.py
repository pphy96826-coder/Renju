from sweep46 import *
if __name__=='__main__':
    register('seedback')
    jobs=[(TABLE['back']+' '+w,45,1,'') for w in ('A15','H10','J8','G11')]
    run(jobs,3)
