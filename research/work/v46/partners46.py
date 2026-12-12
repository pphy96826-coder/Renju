from sweep46 import *
if __name__=='__main__':
    register('partners')
    jobs=[]
    for key in ('g6alt','d7alt','h5alt'):
        for w in ['A15','G11','E7','H10']:
            if moves(w)[0] in origin(key):continue
            jobs.append((TABLE[key]+' '+w,45,1,''))
    run(jobs,3)
