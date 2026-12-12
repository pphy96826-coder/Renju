"""Necessary conditions for a Black win. Never issues a positive certificate.
A losing child invalidates only the Black choice requiring that child.
"""
from functools import lru_cache

# Each mask selects only legal starts of five consecutive intersections.
_START = tuple((dx+15*dy, sum(1<<(x+15*y) for x in range(15) for y in range(15)
                            if 0<=x+4*dx<15 and 0<=y+4*dy<15))
               for dx,dy in ((1,0),(0,1),(1,1),(-1,1)))

def _runs(s):
    """Bitboard of all four-out-of-five holes; occupied holes removed by scan."""
    wins=five=0
    for d,mask in _START:
        b=s>>d;c=b>>d;e=c>>d;f=e>>d
        left=s&b&mask;right=e&f&mask
        middle=left&right
        five |= middle&c
        wins |= ((b&c&right)|((s&c&right)<<d)|(middle<<(2*d))|
                 ((left&c&f)<<(3*d))|((left&c&e)<<(4*d)))
    return wins,five

def bits(s):
    return sum(1<<v for v in s)

def squares(m):
    while m:
        v=m&-m
        yield v.bit_length()-1
        m^=v

@lru_cache(maxsize=60000)
def scan(B,W):
    # Include every possible five in the Black upper bound. Counting a
    # forbidden Black finish could only keep a losing position for search.
    wwin,five=_runs(W)
    if five:return 'white_five',0,0
    bwin,_=_runs(B)
    empty=~(B|W)
    return '',wwin&empty,bwin&empty

def inspect(p):
    assert len(p)%2==0 and len(p)==len(set(p)) and max(p)<225
    why,w,b=scan(bits(p[::2]),bits(p[1::2]))
    if not why and not b:
        if w.bit_count()>=2:why='two_white_wins'
        elif len(p)>=34:why='no_finish'
    return why,tuple(squares(w)),tuple(squares(b))

def block(p):
    """Return the only defensive point if geometry compels one, otherwise None."""
    why,w,b=inspect(p)
    return w[0] if not why and not b and len(w)==1 else None

def exclude(p):
    return bool(inspect(p)[0])

def refutes(p,b,ws):
    """Given the actual frozen list, return one impossible required reply, or None."""
    assert len(p)%2==0 and len(p)==len(set(p)) and b not in p
    B=bits(p[::2])|(1<<b);W=bits(p[1::2])
    why,win,bwin=scan(B,W)
    # A white stone can eliminate at most one immediate Black winning point.
    # If another remains, a double threat alone cannot refute the action.
    for w in ws:
        t=1<<w
        assert 0<=w<225 and not t&(B|W)
        if why or win&t:return w
        if bwin&~t:continue
        if len(p)>=32:return w
        more,five=_runs(W|t)
        if five or (more&~(B|W|t)).bit_count()>=2:return w
    return None

