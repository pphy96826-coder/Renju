"""Account for each remaining White point on the fixed main line up to 35 total plies."""
from sweep46 import *
authored=TABLE['f6']+' F10 D7 E7 E5 D4 G12 J9 I8 J8 F11 G10 D9 E10 D10 C11 D8 D11 D6'
def inspect_line():
    b=Batch();r=Referee();p=P7+moves(authored)
    sites=[]
    try:
        require(p[7] in root(r),'origin')
        for i in range(8,len(p),2):
            q=p[:i];m=p[i];a=p[:i+1]
            require(b.pins[board(q)][0]==m and V.in_area(m,q),'pinned')
            rs=check_action(r,q,m)
            if i==34:
                require(rs is not None and not rs and r.ask(q,black=m).get('terminal')==1,'exact five')
                sites.append(dict(black=35,after=seq(a),path=a.hex(),terminal=True,points=[],groups=[],next=None));print(35,co(m),'legal black five');break
            require(set(rs)==set(range(226))-set(a),'black legal')
            groups,gaps=b.block(a,offers(a))
            next_move=p[i+1] if i+1<len(p) else None
            if next_move is not None and next_move not in gaps:
                gaps.append(next_move)
                groups=[[t,hex(int(mask,16)&~(1<<next_move))] for t,mask in groups if int(mask,16)&~(1<<next_move)]
            print(i+1,co(m),len(gaps),seq(bytes(gaps[:9])),co(next_move) if next_move is not None else '-',next_move in gaps,flush=True)
            sites.append(dict(black=i+1,after=seq(a),groups=groups,points=gaps,path=a.hex(),next=next_move))
        atomic(OUT/'spine.json',dict(line=seq(p),sites=sites))
    finally:b.close();r.close()
if __name__=='__main__':inspect_line()

