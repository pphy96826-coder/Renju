"""Set-based reference judge. Standard library only, no engine or C referee.
For a black trial returns (result, protected empty cells). Any simultaneous
additional white stones outside that set leave the trial result unchanged.
"""
from functools import lru_cache
ALL=(1<<225)-1
OK,FIVE,LONG,FOURS,THREES=range(5)
FIVE_AT=[[] for _ in range(225)]
SIX_AT=[[] for _ in range(225)]
OPEN_AT=[[] for _ in range(225)]
LINES=[]
def bits(m):
    while m:
        v=m&-m
        yield v.bit_length()-1
        m-=v
def tables():
    for x in range(15):
        for y in range(15):
            for u,v in ((1,0),(0,1),(1,1),(1,-1)):
                def bit(i):
                    a,b=x+i*u,y+i*v
                    return 1<<(15*b+a) if 0<=a<15 and 0<=b<15 else 0
                if not bit(4):continue
                segment=sum(bit(i) for i in range(5))
                pair=(segment,bit(-1)|bit(5));LINES.append(pair)
                for p in bits(segment):FIVE_AT[p].append(pair)
                if not bit(5):continue
                six=segment|bit(5)
                for p in bits(six):SIX_AT[p].append(six)
                ends=bit(0)|bit(5);inside=six^ends
                for p in bits(inside):OPEN_AT[p].append((inside,ends,bit(-1)|bit(6)))
    if len(LINES)!=572:raise ValueError('window count')
tables()
def single(n):return n and not n&(n-1)
def completions(B,W,black=True):
    result=0
    for segment,ends in LINES:
        if W&segment or (black and B&ends):continue
        gap=segment&~B
        if single(gap):result|=gap
    return result
@lru_cache(maxsize=100000)
def judge(B,W,p):
    move=1<<p
    if (B|W)&move or p>=225:raise ValueError('invalid black trial')
    T=B|move
    if any(not (T&ends) and T&segment==segment for segment,ends in FIVE_AT[p]):
        return FIVE,move
    if any(T&six==six for six in SIX_AT[p]):return LONG,move
    fours=set();protected=move
    for segment,ends in FIVE_AT[p]:
        if T&ends or W&segment:continue
        gap=segment&~T
        if single(gap):
            fours.add(segment^gap)
            protected|=gap
            if len(fours)>=2:return FOURS,protected
    candidates={}
    for inside,ends,beyond in OPEN_AT[p]:
        if T&(ends|beyond) or W&(inside|ends):continue
        gap=inside&~T
        if single(gap):
            candidates.setdefault(inside^gap,[]).append((gap,ends))
    # Adding whites cannot increase the set of geometric candidates or fours.
    if len(candidates)<2:return OK,move
    protected=move
    true=0
    for extensions in candidates.values():
        for gap,ends in extensions:
            result,dependency=judge(T,W,gap.bit_length()-1)
            protected|=dependency|ends
            if result==OK:
                true+=1
                break
        if true>=2:return THREES,protected
    return OK,protected
