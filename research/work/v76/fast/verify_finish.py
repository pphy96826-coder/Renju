"""Replay the full additional edge after White C11 and Black G11 at parent 39476."""
from reproduce import *
from collections import Counter
prefix=bytes.fromhex('704080417e3e42')
def verify_reply(r):
    w,t,s,regen=r
    p=prefix+bytes([w]);b=s.get('lock',-1)
    x=verify(p,t,19,b)
    if regen:
        fn=prepare if s.get('prepare') else search
        d=fn(p,s['limit'],s['budget'],b,s['strategy'])
        if d.get('token')!=t or d['stats']['ticks']!=s['ticks']:raise ValueError('different proof')
    return x['d']
if __name__=='__main__':
    par=argparse.ArgumentParser()
    par.add_argument('-j',type=int,default=2)
    par.add_argument('--regenerate',action='store_true')
    a=par.parse_args()
    r=load(HERE/'finish.json.gz')
    if len(r)!=218 or set(w for w,t,s in r)!=set(range(225))-set(prefix):raise ValueError('coverage')
    with get_context('fork').Pool(a.j) as pool:
        result=pool.map(verify_reply,[[*v,a.regenerate]for v in r],chunksize=1)
    print('checked',len(result),dict(Counter(result)),'absolute bound',8+max(result))
