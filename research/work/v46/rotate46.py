"""Reconstruct the same responses at the same board reached by a different sequence and re-judge all descendants."""
from stitch46 import *
def transform(pair):
    site,tag=pair
    q=origin(site)
    nxt=origin({'early':'i5','late':'j4','tail':'g4main'}[tag])+q[11:13]
    require(board(q)==board(nxt) and q!=nxt,'not same stones')
    p=nxt[:-1]
    if piece_path(p).exists():return
    r=Referee()
    try:
        t=read_piece(q[:-1]);require(t and t['black']==q[-1] and 'subs' in t,'source')
        u=dict(t,black=nxt[-1])
        verify_root(r,nxt,u)
        print('START',site,tag,seq(p),flush=True)
        n=keep_piece(p,u,'replayed rotation '+site)
        print('SEALED',site,seq(p),n,flush=True)
    finally:r.close()
if __name__=='__main__':
    if '--tail' in sys.argv:
        transform(('g4','tail'));sys.exit(0)
    with mp.get_context('fork').Pool(3,maxtasksperchild=1) as pool:
        pool.map(transform,[('i5e10','early'),('f5e10','late'),('f5d11','late')],chunksize=1)
    print('END')

