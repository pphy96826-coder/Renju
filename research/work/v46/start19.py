from spine46 import *
if __name__=='__main__':
    register('new19')
    a=TABLE['f6']+' F10 D7 '
    jobs=[(a+w,45,1,'') for w in ['A15','H12','G11','E8','E10','F9','D4'] if moves(w)[0] not in P7+moves(a)]
    for row in read(OUT/'spine.json')['sites']:
        if row['black']>=21:
            for w in row['points']:
                if w!=row['next']:jobs.append((row['after'].split(' F9 H9 ')[1]+' '+co(w),40,2,''))
    run(jobs,4)
