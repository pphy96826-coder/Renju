from sweep46 import *
if __name__=='__main__':
    register('small')
    jobs=[(TABLE['d11']+' J3',115,1,'')]
    jobs += [(TABLE[tag]+' '+w,58,1,'') for w in ['A15','H10','G11','J8'] for tag in ['g4','j4']]
    run(jobs,4)
