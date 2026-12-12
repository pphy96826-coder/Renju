"""Revalidate a pair of swapped white moves from their new history before using the children."""
from stitch46 import *
if __name__=='__main__':
    r=Referee()
    try:
        for key in sys.argv[1:]:
            base=origin(key)
            a=origin('i5')+base[-4:-2]
            require(board(a)==board(base) and a!=base,'not a transposition')
            g,u=inspect(a)
            row=dict(after=seq(a),groups=g,points=u)
            atomic(OUT/('map-flip'+key+'.json'),row)
            attempt(r,'flip'+key,row)
    finally:r.close()
