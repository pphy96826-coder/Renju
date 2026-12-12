from patch77 import *
def pos(s):return bytes(map(pt,s.split()))
def seed():
    for f in sorted((HERE/'improve').glob('hint*_8.json.gz')):
        h,t,*_=read(f);p=bytes.fromhex(h)[:-1];yield p,t
hints=dict(seed())
def test(q):
    t=hints[q[:-1]]
    try:
        verify(q,token(q,t),19)
        if guard(q,t):return [q.hex(),t,0,'copy']
    except ValueError:pass
    b=t[-1][0];cost=0
    for v in [b]+([pt('F10')]if b==pt('G11')else []):
        if v in q:continue
        z,r=raw(q,19,810000,8,v);cost+=r['ticks']
        if z and guard(q,z):
            verify(q,token(q,z),19)
            return [q.hex(),z,cost,'rebuild']
    return [q.hex(),None,cost,'fail']
if __name__=='__main__':
    done={canon(bytes.fromhex(h))[0]for h,t,*_ in read(OUT/'patch1.json.gz')if t}
    todo=[bytes.fromhex(h) for g in ('H9','G9')for h,t,c in read(OUT/('pass-'+g+'.json.gz'))if not t and bytes.fromhex(h)[:-1]in hints and canon(bytes.fromhex(h))[0]not in done]
    start=time.monotonic();print('dense',len(todo),flush=True)
    with mp.get_context('fork').Pool(int(sys.argv[1]))as pool:
        rows=list(pool.imap_unordered(test,todo))
    dump(OUT/'patch-dense.json.gz',rows)
    for p,t in hints.items():print(seq(p),cell(t[-1][0]),Counter(r[-1]for r in rows if bytes.fromhex(r[0])[:-1]==p),flush=True)
    print(time.monotonic()-start,flush=True)
