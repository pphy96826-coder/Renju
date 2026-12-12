"""Replay the exact original deterministic sole-block ranking on a private overlay.
Pending means that a rank engine would still be needed. Never infer a White win."""
from last44 import *
def backfill(h):
    data=read(D/('horizon-'+h+'.json'))
    base=D/'end-6'/'checkpoint'/'width-v21'/(h+'-progress.json')
    ranks=read(base)['ranks'];r=Referee()
    try:
        pins=V.proof_pins(True);extra={};cnt=collections.Counter()
        checked={};cn=collections.Counter();known=collections.ChainMap(extra,ranks)
        for line,kind in data['paths'].items():
            if kind!='needs_rank':continue
            require(ok(),'stop');q=moves(line)
            for b in sorted(candidates(q)):
                if not V.in_area(b,q):continue
                a=q+bytes([b]);key=board(a).hex()
                old=known.get(key,[])
                if len(old)>=4 or len(V.fives(a))!=1:continue
                replies=check_action(r,q,b)
                if not replies:continue
                legal=[w for w in replies if w<225 and V.in_area(w,a)]
                if any(w not in legal for w in old):continue
                forced=V.sole_block_order(r,a,legal,old,4)
                if len(forced)==4 and forced[:len(old)]==old:
                    extra[key]=forced
            outcome,t=last(q,r,known,pins,cn)
            require(not t,'unexpected positive')
            checked[line]=outcome;cnt[outcome]+=1
        atomic(D/('forced-'+h+'.json'),dict(counts=dict(cnt),paths=checked,append_only=extra))
        print(h,dict(cnt),len(extra),flush=True)
    finally:r.close()
if __name__=='__main__':
    preflight()
    with (D/'forced.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with mp.get_context('fork').Pool(3) as pool:pool.map(backfill,ROOTS)
        print('DONE')
