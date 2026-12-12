"""Necessary conditions for a Black win. Never issues a positive certificate.
A losing child invalidates only the Black choice requiring that child.
"""
from functools import lru_cache

FIVE = tuple(sum(1<<(x+15*y+i*(dx+15*dy)) for i in range(5))
             for x in range(15) for y in range(15)
             for dx,dy in ((1,0),(1,1),(1,-1),(0,1))
             if 0<=x+4*dx<15 and 0<=y+4*dy<15)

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
    wwin=bwin=0
    for t in FIVE:
        b=t&B;w=t&W
        if not b:
            if t==w:return 'white_five',0,0
            if w.bit_count()==4:wwin |= t^w
        elif not w and b.bit_count()==4:bwin |= t^b
    return '',wwin,bwin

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
    a=p+bytes([b])
    for w in ws:
        if exclude(a+bytes([w])):return w
    return None

