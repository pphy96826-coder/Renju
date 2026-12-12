"""Conservative geometry tests for the 35-ply horizon. Never certifies a positive."""
from functools import lru_cache
try:
    import fastdead59 as tac
except ImportError:
    from common62 import defense as tac

@lru_cache(4096)
def moves32(B,W):
    """All possible Black 33rd moves that leave at least one winning point, excluding no foul."""
    win=tac.scan(B,W)[2]
    if win:return None # direct candidate for the referee
    block=tac.scan(B,W)[1]
    if block.bit_count()>1:return ()
    opt={}
    for d,starts in tac._START:
        five=sum(1<<(i*d) for i in range(5))
        for start in tac.squares(starts):
            line=five<<start
            if W&line:continue
            m=line&~B
            if m.bit_count()!=2:continue
            for v in tac.squares(m):
                if block and not block&(1<<v):continue
                opt[v]=opt.get(v,0)|(m^(1<<v))
    return tuple((v,tuple(tac.squares(m))) for v,m in sorted(opt.items()))

def remaining(p):
    assert len(p)==32 and len(set(p))==len(p) and max(p)<225
    return moves32(tac.bits(p[::2]),tac.bits(p[1::2]))

def impossible(p):
    return tac.exclude(p) or (len(p)==32 and remaining(p)==())

def refutes(p,b,ws):
    direct=tac.refutes(p,b,ws)
    if direct is not None:return direct
    if len(p)==30:
        for w in ws:
            if impossible(p+bytes([b,w])):return w
    return None

def main():
    from common62 import HERE,D,read,todo,label,co,key
    import json
    from collections import Counter
    orders={key(bytes.fromhex(h)):ws for h,ws,_ in read(D/'result/extra.json')}
    out=[];stats=Counter()
    for p,qs in todo().items():
        for q in qs:
            if len(q)!=32:continue
            ops=remaining(q);assert ops is not None
            vals=[]
            for b,ww in ops:
                a=q+bytes([b]);ws=orders.get(key(a))
                guard=len(ww)==1 and ws is not None and ww[0] in ws
                vals.append(dict(b=b,finish=ww,known=bool(ws),guard=guard))
                stats['actions']+=1;stats['frozen_block']+=int(guard)
            dead=all(x['guard'] for x in vals)
            stats['positions']+=1
            stats['no_finish']+=not bool(ops)
            stats['dead']+=dead
            out.append(dict(origin=p.hex(),q=q.hex(),path=label(q),dead=dead,actions=vals))
    print(stats)
    (HERE/'horizon.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':
    from common62 import HERE
    main()
