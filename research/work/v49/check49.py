"""Replay disjoint White-4 subgraphs in fresh referees. The single original driver separately checks the complete root."""
from assemble49 import *
from bench48 import split
def replay(w):
    g=split(d['graph'],w);p=bytes(g['path']);req=required(V,g);r=Referee();t=time.monotonic()
    try:
        require(reachable(p,r,pins),'illegal path')
        n=verify(r,p,g,4,allr,pins,35)
        digest=validate(g,req,corekey(),35).hex()
        print('REPLAY',seq(p),n,round(time.monotonic()-t,2),flush=True)
        return dict(path=seq(p),nodes=n,digest=digest)
    finally:r.close()
def test():
    global d,pins,allr
    d=read(RELEASE/'candidate.json');g=d['graph'];s=g['nodes'][0]
    allr,patch=merge(read(RAW/'7061-progress.json')['ranks'],required(V,g));pins=V.proof_pins(True)
    k=board(P9+bytes([s['black']])).hex()
    require(validate(g,d['ranks'],corekey(),35).hex()==d['digest'] and len(patch)==d['extensions'],'hash')
    r=Referee()
    try:
        require(s['black']==pins[board(P9)][0] if board(P9) in pins else True,'pin')
        rr=check_action(r,P9,s['black']);require(rr and set(s['order'])<=set(rr) and s['order']==allr[k][:4],'root')
        for w,order in [(4,allr[k][::-1]),(8,allr[k])]:
            try:V.verify_phase(r,g,P9,w,{k:order},pins,max_ply=35)
            except ValueError:pass
            else:raise ValueError('false width/orientation accepted')
    finally:r.close()
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:rows=pool.map(replay,s['order'])
    atomic(RELEASE/'sliced.json',dict(hash=d['digest'],branches=rows,wrong_order_rejected=True,wrong_width_rejected=True))
    print('CHECKED',len(rows),d['digest'])
if __name__=='__main__':test()

