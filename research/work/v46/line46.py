from sweep46 import *
if __name__=='__main__':
    register('line')
    g=TABLE['h11']+' '
    jobs=[(TABLE['d7']+' D6',110,3,'I8 E5 I10 H10'),(g+'F6',90,1,'I8 H12 H10 J8'),(g+'H12',105,1,'I8 D10 J8 J11')]
    for w in ['H7','H6','E7']:jobs.append(('I8 H5 '+w,75,1,'G6'))
    for w in ['J11','G8','E6','I6','I5']:jobs.append(('I8 H5 I7 I10 '+w,82,1,''))
    jobs += [('I8 H5 I7 H7 H6',95,1,'I10 H10 G8'),('I8 H5 I7 I6 A15',55,1,'')]
    run(jobs,5)
