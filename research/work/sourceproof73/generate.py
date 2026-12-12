"""Reconstruct the White strategy. The verifier uses no preferred moves or solver."""
import json
from common import *

# 178 replies use G8. These are the 18 exceptions, grouped by the White reply.
EXCEPTIONS={'H6':'D2 E3 H10 H9','J6':'F2 G3 K7','G7':'D4 F7','E8':'E4 E6',
            'K10':'G6 J9','J9':'K10','I9':'I7','F9':'G8','K7':'J6','E9':'E8'}
WHITE4={b:w for w,line in EXCEPTIONS.items() for b in line.split()}

def immediate(b,color):
    mask=(C.c_ubyte*225)()
    lib.winning_points(b.stones,color,mask)
    return [ALL[i] for i,x in enumerate(mask) if x]

def defense(b):
    win=immediate(b,WHITE)
    if win:return win[0]
    need=immediate(b,BLACK)
    require(len(need)<=1,'unanswered double threat')
    if need:return need[0]
    return next(m for m in ('H6','G7','I9','H5','E8') if not b.stones[INDEX[m]])

def layer(b,ply):
    node={'fouls':{},'by_white':{}}
    if ply==25:node['next']={}
    for m in moves(b):
        t=play(b,m)
        if t.reason==FOUL:
            node['fouls'][m]=reason(b,m)
            continue
        require(not t.reason,'Black finishes at '+m)
        if ply==23:w='I4' if m=='E7' else 'E7'
        elif ply==25:w=WHITE4.get(m,'G8')
        else:w=defense(t)
        node['by_white'].setdefault(w,[]).append(m)
        after=play(t,w)
        if ply==25:
            require(not after.reason,'unexpected terminal after '+m+' '+w)
            node['next'][m]=layer(after,27)
    return node

b=start()
doc={'history':MOVES,'plies':7,'black23':layer(b,23),'black25':layer(play(play(b,'E7'),'I4'),25)}
(ROOT/'proof.json').write_text(json.dumps(doc,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n',encoding='utf-8')
