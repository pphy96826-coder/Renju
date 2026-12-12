from sweep46 import *
if __name__=='__main__':
    register(sys.argv[1]);jobs=[]
    for key in sys.argv[2:]:
        q=origin(key)
        for w in moves('A15 H10 G11 D7 I12'):
            if w not in q:jobs.append((TABLE[key]+' '+co(w),52,1,''))
    x=origin('cross')
    require(board(x)==board(origin('d7alt')+moves('F6 G6')),'unshared cross')
    run(jobs,5)
