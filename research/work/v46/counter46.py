from sweep46 import *
if __name__=='__main__':
    register('counter')
    jobs=[('I8 H5 I7 I6 I10 I11 '+w,45,1,'') for w in ('A15','H6','H7','G8','J8','J9')]
    run(jobs,3)
