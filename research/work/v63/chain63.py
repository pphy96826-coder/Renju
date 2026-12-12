"""Replay the forced J4-K3-J3 defense in the search scope, then test other Black choices under the same referee."""
from base63 import *
P=bytes.fromhex('70517f6d805f437b896181826090719eac74666f8d639d8e7d7e5040')
def rankcheck(u,f,p,b):
    legal=check_action(u.r,p,b)
    require(legal and V.in_area(b,p),'invalid attack')
    ws=u.rank8(p,b)
    require(len(ws)==8 and set(ws)<=set(legal) and all(V.in_area(w,p+bytes([b])) for w in ws),'unranked')
    return ws
def audit(f,u,base):
    a=P+bytes([110]);v=174;k=190;j=189
    require(seq(a[24:])=='F7 G7 F10 E11 F8' and reachable8(P,u.r,u.pins),'wrong coordinates')
    ws=rankcheck(u,f,P,110)
    require(ws[6]==v and rt(a) in base,'unranked J4')
    p=a+bytes([v]);why,white,black=defense.inspect(p)
    require(not why and white==(k,) and not black,'not forced')
    others=[b for b in range(225) if b not in p and b!=k]
    out=V.ask_many(u.r,[(p,dict(black=b)) for b in others])
    require(len(out)==len(others)==194,'truncated')
    for b,o in zip(others,out):
        require(V.extends_white_five(p+bytes([b,k])) and o in ({'error':'White can win or draw immediately'},{'terminal':2}),'other block possible')
    w2=rankcheck(u,f,p,k)
    require(w2[1]==j and rt(p+bytes([k])) in base,'unranked J3')
    q=p+bytes([k,j]);t=horizon.remaining(q)
    require(t and len(t)==2,'endgame')
    recorded=next(r for r in read(HOME62/'horizon.json')['rows'] if r['path']==q.hex())
    variants=[]
    for b,wins in t:
        rank=rankcheck(u,f,q,b)
        require(len(wins)==1 and wins[0] in rank and not defense.inspect(q+bytes([b,wins[0]]))[2],'final block')
        require(next(r['order'] for r in recorded['actions'] if r['b']==b)==rank,'order mismatch')
        variants.append(dict(black=b,white=wins[0],rank=rank,frozen=rt(q+bytes([b])) in base))
    doc=dict(base=HASH62,profile=ident8(),path=P.hex(),order29=ws,order31=w2,all=others,negative=out,variants=variants,
             referee=sha(Path('course-proof').read_bytes()).hex())
    atomic(HOME63/'forced.json',doc)
    print('WITHDRAW',seq(P),ws.index(v)+1,w2.index(j)+1,len(others),variants,flush=True)
def probe():
    f=init63();base=set(f.rank)
    with tempfile.TemporaryDirectory(dir=HOME63) as td:
        db=Path(td)/'audit.sqlite';copy_db(SEARCH,db);use(f,db);supplements(f)
        u=Local8(td);u.counts=Counter()
        try:
            audit(f,u,base)
            groups=[]
            for i in [28,26,24,22,20,18,16,14,12,10,8]:
                p=P[:i];old=P[i] if i<len(P) else 110
                row=dict(path=p.hex(),prior=old);plan=[]
                for restrict in (False,True):
                    opts,tape=u.native.step(p,440,3,excluded=[old] if restrict else [])
                    moves=[r['move'] for r in opts]
                    require(not restrict or old not in moves,'domain failure')
                    plan.append(moves)
                row['trials']=plan
                extra=[173,189,155,169,174] if i in (26,28) else []
                if i==26:extra+=[64,80,110]
                row['tests']=[]
                for b in dict.fromkeys(plan[1]+extra):
                    if b==old or b in p:continue
                    d=step(u,p,b);event=dict(b=b)
                    if not d:event['reject']='illegal or immediate'
                    elif d.get('terminal'):event['terminal']=True
                    else:
                        event.update(ws=d['ws'],miss=d['miss'],block=defense.refutes(p,b,d['ws']))
                    row['tests'].append(event)
                print('OR',len(p)+1,seq([old]),seq(plan[0]),seq(plan[1]),[(seq([x['b']]),len(x['miss']) if 'miss'in x else '-',x.get('block')) for x in row['tests']],flush=True)
                groups.append(row)
                atomic(HOME63/'tested.json',dict(base=HASH62,groups=groups))
            print('END AUDIT',flush=True)
        finally:u.close()
if __name__=='__main__':probe()
