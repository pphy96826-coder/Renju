"""Optional adapter for a live worker. Caller owns the rank database and supplies the project callbacks."""
from horizon74 import Bound,valid,c_foul

def confirm33(p,f,u,rt,board,check_action,lib,budget=10,*,must_block=True):
    """Only expand essential ranking requests. Candidate and unknown are not proofs.
    Requires a verified 32-stone legal Black-to-move position. Called from the
    rank-owning parent; do not propagate in-memory writes between sibling workers.
    """
    if len(p)!=32:raise ValueError('not Black 33')
    def lookup(a):return f.rank.get(rt(a),[])[:8]
    checker=Bound(lookup,c_foul(lib),must_block=must_block)
    first=checker.last3(p)
    if first['state']!='unknown':return first
    requested=[]
    for b in first['missing']:
        if len(requested)>=budget:break
        a=p+bytes([b]);pin=u.pins.get(board(p))
        if pin and pin[0]!=b:continue
        legal=check_action(u.r,p,b)
        if not legal:continue
        ws=u.rank8(p,b)
        if not valid(a,ws) or not set(ws)<=set(legal):continue
        k=rt(a);old=f.rank.get(k,[])
        if list(ws[:len(old[:8])])!=list(old[:8]):raise ValueError('rank drift')
        if len(old)<8:f.rank[k]=list(ws)
        requested.append((a.hex(),list(ws)))
        state=checker.last3(p)
        if state['state']!='unknown':break
    final=checker.last3(p)
    final['new_rank_keys']=requested
    return final
