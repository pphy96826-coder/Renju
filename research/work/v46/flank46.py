"""Try alternate first decisions in the remaining H7 branch. Keep both live H11 siblings independent."""
from residual46 import *
if __name__=='__main__':
    register('flanks');jobs=[]
    for white,options in [('H12','F11 G10 G12 I10'),('F6','I10 D10 C11 J11')]:
        p=TABLE['h11']+' '+white
        for b in options.split():
            q=P7+moves(p+' '+b);row=inspect(q)
            if not row or len(row[1])>8:continue
            g,u=row
            atomic(OUT/('map-alt'+white+b+'.json'),dict(after=seq(q),groups=g,points=u))
            for w in u:
                if not piece_path(q+bytes([w])).exists():jobs.append((p+' '+b+' '+co(w),32,1,''))
    print('BATCH',len(jobs))
    with mp.get_context('fork').Pool(5,maxtasksperchild=1) as pool:pool.map(retry,jobs,chunksize=1)
    print('END')
