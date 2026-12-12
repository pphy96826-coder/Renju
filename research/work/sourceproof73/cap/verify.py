"""Proof verifier. No search, rankings, preferred White moves or C winning_points calls."""
import csv,hashlib,json
from collections import Counter
from functools import lru_cache
from common import *

def unique(items):
    d={}
    for k,v in items:
        require(k not in d,'duplicate JSON key '+k)
        d[k]=v
    return d

# A winning move fills the only hole of an unblocked five-window.
# Black requires exactly five, so a Black neighbor beyond either end disqualifies that window.
def lines():
    for x in range(15):
        for y in range(15):
            for dx,dy in ((1,0),(0,1),(1,1),(-1,1)):
                def bit(i):
                    u=x+i*dx;v=y+i*dy
                    return 1<<(u+15*v) if 0<=u<15 and 0<=v<15 else 0
                if bit(4):
                    yield sum(bit(i) for i in range(5)),bit(-1)|bit(5)

LINES=tuple(lines())
require(len(LINES)==572,'wrong board geometry')
@lru_cache(maxsize=30000)
def gaps(black):
    hits=[]
    for window,beyond in LINES:
        if black&beyond:continue
        gap=window&~black
        if gap and not (gap&(gap-1)):hits.append((window,gap))
    return hits

def has_win(black,white):
    return any(not white&window for window,_ in gaps(black))

def bit(m):return 1<<INDEX[m]
def branch(b,node,ply,totals,rows,B,W):
    require(b.next==BLACK and b.count==ply-1 and not b.reason,'bad entry')
    require(set(node)==({'by_white','fouls','next'} if ply==31 else {'by_white','fouls'}),'bad keys')
    replies={}
    for w,bs in node['by_white'].items():
        require(w in INDEX and type(bs)==list and bs,'bad reply')
        for m in bs:
            require(m in INDEX and m not in replies,'repeated Black move '+m)
            replies[m]=w
    fouls=node['fouls']
    legal=set(replies)
    require(legal.isdisjoint(fouls) and legal|set(fouls)==set(moves(b)),'incomplete Black coverage')
    if ply==31:require(set(node['next'])==legal,'missing subtree')
    totals[f'black{ply}_legal']+=len(legal)
    totals[f'black{ply}_fouls']+=len(fouls)
    for m in moves(b):
        t=play(b,m)
        if m in fouls:
            require(t.reason==FOUL and t.winner==WHITE and fouls[m]==reason(b,m),'false foul '+m)
            if ply==31:rows.append([m,fouls[m],'',0,0])
            continue
        require(not t.reason,'Black wins or is illegal at '+m)
        w=replies[m];a=play(t,w)
        require(near(w,(ALL[i] for i,x in enumerate(t.stones) if x)),'White outside generation area '+w)
        totals['white_replies_in_area']+=1
        B2=B|bit(m);W2=W|bit(w)
        if ply==29:
            if m=='E7':
                require(w=='I4' and not a.reason,'missing I4')
            else:
                require(w=='E7' and a.reason==FIVE and a.winner==WHITE,'White does not finish '+m)
                totals['white30_immediate']+=1
        elif ply==31:
            require(not a.reason,'premature terminal')
            child=node['next'][m]
            branch(a,child,33,totals,rows,B2,W2)
            rows.append([m,'合法',w,193-len(child['fouls']),len(child['fouls'])])
        elif a.reason:
            require(a.reason==FIVE and a.winner==WHITE,'incorrect terminal')
            totals['white34_immediate']+=1
        else:
            require(a.count==34 and a.next==BLACK,'unexpected horizon')
            require(not has_win(B2,W2),'Black can win on move 35')
            totals['no_five_on_35']+=1
            totals['last_moves_covered']+=225-34

def verify(doc):
    require(set(doc)=={'history','plies','black29','black31'} and doc['history']==MOVES and doc['plies']==7,'bad context')
    b=start();B=sum(map(bit,MOVES[::2]));W=sum(map(bit,MOVES[1::2]))
    totals=Counter();rows=[]
    totals['prefix_outside_area']=sum(1 for i,m in enumerate(MOVES) if i and not near(m,MOVES[:i]))
    require(totals['prefix_outside_area']==0,'not a generated history')
    branch(b,doc['black29'],29,totals,rows,B,W)
    branch(play(play(b,'E7'),'I4'),doc['black31'],31,totals,rows,B|bit('E7'),W|bit('I4'))
    return totals,rows

def negative(source):
    def omitted(n):n['by_white']['G8'].pop(0)
    def duplicate(n):n['by_white']['G8'].append('F7')
    def wrong(n):n['fouls']['I9']='三三'
    def attack(n):
        n['by_white']['G7'].remove('F7')
        n['by_white']['G8'].append('F7')
    def missing(n):n['next']['A15']['by_white'].clear()
    def blocked(n):
        child=n['next']['A15']
        child['by_white']['G7'].remove('F7')
        child['by_white'].setdefault('A14',[]).append('F7')
    rejected=[]
    for mutation in (omitted,duplicate,wrong,attack,missing,blocked):
        doc=json.loads(source);mutation(doc['black31'])
        try:verify(doc)
        except ValueError as e:rejected.append(str(e))
        else:raise RuntimeError('mutation accepted '+mutation.__name__)
    return rejected

if __name__=='__main__':
    source=(ROOT/'proof.json').read_bytes()
    doc=json.loads(source,object_pairs_hook=unique)
    totals,rows=verify(doc)
    with (ROOT/'black31.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['黑31','裁定','白32','黑33合法数','黑33禁手数'])
        out.writerows(rows)
    result={'conclusion':'no forced black five within 7 plies','counts':dict(totals),'rejected':negative(source),
            'sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('proof.json','black31.csv','rules.c','rules.h','forbidden.c','audit.c','common.py','build.sh','generate.py','verify.py')}}
    (ROOT/'verified.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    print(totals,result['rejected'])
