"""Try thin non-book candidates at each open H11 reply. Recheck a complete parent before committing it."""
from residual46 import *
from stitch46 import attempt
if __name__=='__main__':
    register('side');todo=[]
    for k in ['H12F11','H12G10','H12I10','F6D10','F6J11','F6C11','F6I10']:
        z=read(OUT/('map-alt'+k+'.json'));q=moves(z['after'])
        for w in z['points']:
            p=q+bytes([w])
            if not piece_path(p).exists():todo.append((seq(p[7:]),75,3,''))
    print('BATCH',len(todo))
    with mp.get_context('fork').Pool(5,maxtasksperchild=1) as pool:pool.map(retry,todo,chunksize=1)
    r=Referee()
    try:
        for k in ['H12F11','H12G10','H12I10','F6D10','F6J11','F6C11','F6I10']:
            attempt(r,'alt'+k,read(OUT/('map-alt'+k+'.json')))
    finally:r.close()
    print('END')
