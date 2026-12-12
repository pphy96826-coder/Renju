"""Reload the verified base; separate planning history never mutates the archived search tree."""
from base60 import *
HASH59='d033ee45265882e4f39d218b2bbd3ebf66ada247708c546522378f5b6f1775db'
INDEX59='500cf73c989dc4ba4e831719ddbb0434b8c6321b2fc4c6e4f1ef3338e60344d4'
def locked60():
    guard60()
    require(sha((S59/'delta.json').read_bytes()).hex()==HASH59 and sha((S59/'frontier.json').read_bytes()).hex()==INDEX59,'data mismatch')
    require(read(HOME59/'sealed-result.json')['sha256']==HASH59 and read(HOME59/'current.json')==read(HOME59/'sealed-result.json'),'unconfirmed')
def load60(name):
    m=read(HOME60/(name+'.json'));b=(HOME60/(name+'.dat')).read_bytes()
    require(m['source']==sha((HOME59/'joint.json').read_bytes()).hex() and m['profile']==ident8() and m['base']==HASH58 and sha(b).hex()==m['digest'],'bad cache')
    return Safe(io.BytesIO(b)).load()
def restore60():
    locked60();t=time.monotonic();prefer()
    f=Forest.__new__(Forest);f.__dict__.update(load60('base'))
    meta=read(S59/'delta.json')
    repair8.forest=f;repair8.profile=bytes.fromhex(ident8())
    with (HOME60/'build.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not DB60.exists():
            tmp=HOME60/'init-new.sqlite';copy_db(DB59,tmp);tmp.replace(DB60)
    repair8.STORE=seed50.stitch8.STORE=DB60;supplements(f)
    solve50.safe=live60;repair51.HOME51=HOME60;seal51.live=live60
    f.propagate()
    require(cover_actual(f)==read(S59/'coverage.json'),'coverage')
    require(obligations(f)==read(S59/'edges.json')['open'] and report8(f)['rows']==read(S59/'pressure.json')['rows'],'links')
    require([q.hex() for q in f.frontier()]==read(S59/'frontier.json')['paths'],'frontier')
    require(len(f.ready)==meta['parents'] and len(f.gaps)==meta['open'] and not f.bypassed and len(f.maximal)==meta['roots'],'coverage mismatch')
    print('RELOAD BASE',len(f.maximal),len(f.ready),len(f.gaps),len(f.frontier()),round(time.monotonic()-t,4),flush=True)
    return f
def warm(f):
    t=time.monotonic()
    grow(f)
    action,extra,attempts=load60('history')
    for k,v in extra.items():f.trees.setdefault(k,v)
    fast55.history={k:{b:v[:4] for b,v in a.items()} for k,a in action.items()}
    print('WARM',len(action),len(extra),len(attempts),round(time.monotonic()-t,4),flush=True)
    return action,attempts
def targets():
    return [(bytes.fromhex(h),i) for g in read(S59/'next.json')['groups'] for h,i in zip(g['paths'],g['indices'])]
def sources(f,p):
    a=p[:-1];ws=f.rank[rt(a)][:8]
    require(ws.index(p[-1])>=4,'rank')
    return [(i,w,f.ready.get(rt(a+bytes([w]))) or f.trees.get(rt(a+bytes([w])))) for i,w in enumerate(ws[:4])]
def survey(f):
    rows=[p for p,i in targets() if i>=4]
    print('FIRST FOUR',len(rows),Counter(sum(t is not None for i,w,t in sources(f,p)) for p in rows),Counter(t[0] if t else '-' for p in rows for i,w,t in sources(f,p)),flush=True)
if __name__=='__main__':
    f=restore60();survey(f);warm(f);survey(f)

