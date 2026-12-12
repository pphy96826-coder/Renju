"""Independently replay proof subtrees on exchanged White plies. No writes to width-v21."""
from fresh47 import *
import fresh47 as fp
BASE=HOME47/'exchanged'
def alias(w):
    start=time.monotonic()
    r=Referee()
    try:
        orig=P7+bytes([w]);q=ANCHOR[:-1]+bytes([w,P7[-1],ANCHOR[-1]])
        require(reachable(q,r,V.proof_pins(True)) and board(q)==board(orig) and len(q)==len(orig),'different position')
    finally:r.close()
    def swapped_prefix(p,r,pins):
        if p[:8]!=q or len(p)%2 or not 8<=len(p)<=34 or len(set(p))!=len(p) or max(p)>=225:return False
        if V.extends_white_five(p):return False
        for i in range(2,len(p),2):
            a=p[:i];b=p[i];pin=pins.get(board(a))
            if (pin and pin[0]!=b) or not V.in_area(b,a):return False
            replies=check_action(r,a,b)
            if not replies or p[i+1] not in replies:return False
        return True
    fp.legal47=swapped_prefix
    t=tree['subs'][str(w)];h,n=virtual(q,t)
    require(n==inputs[str(w)]['nodes'],'changed count')
    tmp=BASE/co(w);tmp.mkdir(exist_ok=True)
    fp.CHECK=tmp;fp.root_hash=h
    fp.work=plan(t,q)
    require(sum(x[2] for x in fp.work)==n,'partition')
    print('START',co(w),len(fp.work),n,flush=True)
    total=0
    with mp.get_context('fork').Pool(int(sys.argv[1]),maxtasksperchild=140) as pool:
        for j,cnt in enumerate(pool.imap_unordered(check_chunk,range(len(fp.work)),chunksize=1),1):
            total+=cnt
            if j%200==0:print('REPLAY',co(w),j,total,flush=True)
    require(total==n and go(),'incomplete')
    row=dict(origin=seq(orig),q=seq(q),pos=board(q).hex(),sha=sha(cl.js(t)).hex(),digest=h,first=co(t['black']),cap=35,nodes=n,
       parent=base['digest'],judge=fp.judge,white=len(t['subs'])+sum(int(h,16).bit_count() for l,h in t['groups']),nopass=True,
       chunks=len(fp.work),manifest={p.hex():sha((tmp/(p.hex()+'.json')).read_bytes()).hex() for p,*_ in fp.work},
       seconds=time.monotonic()-start,passed=True)
    atomic(BASE/(co(w)+'.json'),row);print('PASS',co(w),row['first'],n,row['seconds'],flush=True)
if __name__=='__main__':
    BASE.mkdir(exist_ok=True)
    with (BASE/'guard.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        base=read(HOME47/'verified.json')
        require(base['passed'] and base['nodes']==8877541 and base['after']==seq(P7) and go(),'proof')
        fp.judge=sha(Path('course-proof').read_bytes()).hex()
        require(base['judge']==fp.judge,'judge')
        inputs=read(SEALS/(base['digest']+'.json'))['inputs'];tree=load47(ANCHOR)
        for w in moves('I8 E7 H7'):
            if (BASE/(co(w)+'.json')).exists():raise ValueError('already present')
            alias(w)


