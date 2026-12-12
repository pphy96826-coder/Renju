"""Split thin responses so independently validated successes survive a failed parent."""
from sweep46 import *
d=TABLE['d7alt']+' '
menu={'f10a':d+'F10 F11','d8a':d+'D8 E7','e7a':d+'E7 D8','d6a':d+'D6 F11','g6a':d+'G6 I8',
      'g6b':d+'G6 E7','f10b':d+'F10 D10','d8b':d+'D8 G12','e7b':d+'E7 I8','d6b':d+'D6 D11'}
def prep():
    register(sys.argv[1])
    rows=[];used=set()
    for k in sys.argv[2:]:
        a=P7+moves(menu[k]);gaps=inspect(a)
        if not gaps:continue
        g,u=gaps
        require(len(u)<=16,'not thin')
        atomic(OUT/('map-'+k+'.json'),dict(after=seq(a),groups=g,points=u))
        for w in u:
            q=a+bytes([w]);key=board(q)
            if key in used or piece_path(q).exists():continue
            used.add(key)
            rows.append((menu[k]+' '+co(w),43,1,''))
    run(rows,4)
if __name__=='__main__':prep()
