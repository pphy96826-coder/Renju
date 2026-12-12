"""Conservative Renju width-8 cutoffs. Never produces a positive claim.
Call cut(p,b,ws,lookup) only on nonterminal legal Black actions, with that
action's actual frozen eight. lookup(p,b) -> verified eight, None if unknown.
Possible forbidden Black wins are deliberately left to the referee.
"""
from functools import lru_cache
import fastdead59 as tac

_WINDOWS=tuple(sum(1<<(i+d*j) for j in range(5)) for d,starts in tac._START for i in tac.squares(starts))

def _edge(graph,m):
    r=m&-m;s=m^r
    i=r.bit_length()-1;j=s.bit_length()-1
    graph[i]=graph.get(i,0)|s;graph[j]=graph.get(j,0)|r

@lru_cache(maxsize=4096)
def _shape(B,W):
    black={};white={};extra={}
    for t in _WINDOWS:
        bb=t&B;ww=t&W
        if not ww:
            m=t^bb;n=m.bit_count()
            if n==2:_edge(black,m)
            elif n==3:
                for i in tac.squares(m):_edge(extra.setdefault(i,{}),m^(1<<i))
        elif not bb and ww.bit_count()==3:_edge(white,t^ww)
    return tac.scan(B,W),black,white,extra

def _view(p):
    return _shape(tac.bits(p[::2]),tac.bits(p[1::2]))

def _valid(a,ws):
    return ws is not None and len(ws)==8==len(set(ws)) and all(type(w) is int and 0<=w<225 and w not in a for w in ws)

def rank_priority(p):
    """Prefer immediate attacks and moves stopping every White fork. Not a proof."""
    (_,win,own),bl,wh,_=_view(p)
    empty=[v for v in range(225) if v not in p]
    if own:return list(tac.squares(own))
    if win:return list(tac.squares(win))
    def okay(b):return all(w==b or (m&~(1<<b)).bit_count()<2 for w,m in wh.items())
    return [b for b in empty if b in bl or okay(b)]

def _replies(p,b,ws):
    """For a ranked White reply, return all the necessary follow-up checks.
    The caller must not interpret an unranked hypothesis as a refutation.
    """
    (why,win,own),bl,wh,extra=_view(p)
    bit=1<<b
    if why or own&bit:return
    # At a legal action the Black move cannot leave a white one-move win.
    # Preserve this guard for use in offline suggestions.
    if win&~bit:return
    immediate=own|bl.get(b,0)
    if immediate.bit_count()>=2:return
    late=len(p)==30
    more=extra.get(b,{}) if late else {}
    for w in ws:
        t=1<<w
        if immediate&~t:continue
        threats=wh.get(w,0)&~bit
        if threats.bit_count()>=2:
            yield w,'fork',()
            continue
        if not late:
            if threats:yield w,'forced',((threats.bit_length()-1,None),)
            continue
        # Black 33 must leave a potential 35th-move win. Every two-hole
        # window after Black 31 was either an old pair or a filled triple.
        # White 32 only removes incident edges from this small graph.
        if threats:
            options=(threats.bit_length()-1,)
        else:
            options=sorted(bl.keys()|more.keys())
        guards=[]
        for c in options:
            if c==b or c==w:continue
            wins=(bl.get(c,0)|more.get(c,0))&~(t|bit)
            if wins.bit_count()>1:break
            if wins:guards.append((c,wins.bit_length()-1))
        else:
            yield w,('sole' if guards else 'expired'),tuple(guards)

def routes(p,b,ws):
    """Suggestions ordered by additional rank checks. No implication for width 8 unless checked."""
    assert len(p) in (26,28,30) and b not in p
    return sorted(_replies(p,b,ws),key=lambda row:(len(row[2]),row[1]!='fork'))

def proposals(p,b):
    """Try just tactical White replies before querying the actual order."""
    (_,_,own),bl,wh,_=_view(p)
    points=set(tac.squares(own|bl.get(b,0)))|wh.keys()
    return routes(p,b,sorted(points-{b}))

def cut(p,b,ws,lookup=None):
    """Return a ranked refutation of b, never of another action at p.
    Pass only an already checked frozen rank list. No assumptions if the
    continuation order is missing. A rank-free child result means no more
    rank checks after the supplied initial list.
    """
    if len(p) not in (26,28,30) or b in p:return None
    a=p+bytes([b])
    if not _valid(a,ws):return None
    for w,kind,asks in routes(p,b,ws):
        q=a+bytes([w])
        if not asks:return dict(a=a.hex(),w=w,kind=kind)
        if lookup is None:continue
        if kind=='forced':
            c=asks[0][0];next_ws=lookup(q,c)
            if not _valid(q+bytes([c]),next_ws):continue
            reply=cut(q,c,next_ws,lookup)
            if reply:return dict(a=a.hex(),w=w,kind=kind,next=reply)
        else:
            blocks=[]
            for c,stop in asks:
                next_ws=lookup(q,c)
                if not _valid(q+bytes([c]),next_ws) or stop not in next_ws:break
                blocks.append([c,stop])
            else:return dict(a=a.hex(),w=w,kind=kind,blocks=blocks)
    return None
