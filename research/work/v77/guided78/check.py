"""Verify the hint archive, not any proof."""
from model import *
from guided78 import lookup,suggest,diversify
def check():
    d=report('s22')
    hints=read(D/'hints.json.gz')
    assert set(hints)==set(d['frontier'])|{h[:-2]for h in d['plan'].values()}
    tested=pinned=0
    for h,bs in hints.items():
        q=bytes.fromhex(h)
        assert group(q)in TAG and len(q)<=34 and len(q)%2==0
        assert len(set(bs))==len(bs) and len(bs)<=12
        B,W=mask(q[::2]),mask(q[1::2])
        m=area(q);win=completions(B,W);counter=completions(W,B,False)
        pin=must(q)
        if pin>=0:
            assert bs==[pin];pinned+=1
        for b in bs:
            assert (1<<b)&m and guard(q,b)
            kind=judge(B,W,b)[0]
            assert kind in (OK,FIVE)
            if win:assert (1<<b)&win
            if counter and not win:assert 1<<b==counter
            tested+=1
        if h in d['frontier']:
            assert lookup(q)==bs
            assert suggest(q,3)[:len(bs[:3])]==bs[:3]
    print(len(hints),'records',tested,'legal candidates',pinned,'pinned')
if __name__=='__main__':check()
