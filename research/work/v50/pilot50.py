"""Use the frozen choices for every opening. Only the exact, replayed subgraphs can be published."""
from seed50 import *
import io,pickle
from types import SimpleNamespace
CACHE=U/'base.dat'
class Safe(pickle.Unpickler):
    def find_class(self,*args):raise ValueError('non-data object')
def faster():
    checks()
    if not CACHE.exists():
        f=prior();setup(f)
        raw=pickle.dumps((f.rank,f.trees),5)
        with CACHE.with_suffix('.tmp').open('xb') as tmp:tmp.write(raw)
        CACHE.with_suffix('.tmp').replace(CACHE)
        atomic(U/'base.json',dict(hash=sha(raw).hex(),profile=ident8(),prev=sha((F4/'delta.json').read_bytes()).hex()))
    else:
        b=read(U/'base.json');raw=CACHE.read_bytes()
        require(sha(raw).hex()==b['hash'] and ident8()==b['profile'] and sha((F4/'delta.json').read_bytes()).hex()==b['prev'],'cache')
        rank,trees=Safe(io.BytesIO(raw)).load();f=SimpleNamespace(rank=rank,trees=trees)
        setup(f)
    require(len(f.trees)==362440 and len(f.rank)>=259876,'cache size')
    return f
def score(x):
    v=str(x.get('eval',''))
    if v.startswith('+M') and v[2:].isdigit():return int(v[2:])
    if v.startswith('-M'):return 999
    return 200-int(v)/10000 if v.lstrip('-').isdigit() else 200
def step(u,p,b):
    if b in p or not V.in_area(b,p):return
    if board(p) in u.pins and u.pins[board(p)][0]!=b:return
    rr=check_action(u.r,p,b)
    if rr is None:return
    if not rr:return dict(p=p.hex(),b=b,ws=[],have={},miss=[],terminal=True)
    if len(p)>=34:return
    ws=u.rank8(p,b)
    if len(ws)!=8:return
    a=p+bytes([b]);have={};miss=[]
    for w in ws:
        q=a+bytes([w]);t=u.direct(q)
        if not t:miss.append(w)
        elif t[0]=='g':have[str(w)]='tree'
        elif t[0]=='v':have[str(w)]=list(t[1])
        elif t[0]=='t':have[str(w)]=[t[1]]
        else:raise ValueError('unsupported cached proof')
    return dict(p=p.hex(),b=b,ws=ws,have=have,miss=miss)
def options(t):
    p,rows,ms=t
    require(safe(),'stopped')
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            if rows is None:
                choices=u.query(p,ms,3)
                rows=u.native.last_rows if choices else []
            seen=set();out=[]
            if board(p) in u.pins:rows=[dict(move=u.pins[board(p)][0],eval='book')]
            for row in sorted(rows,key=score):
                b=row['move']
                if b in seen:continue
                seen.add(b);d=step(u,p,b)
                if not d:continue
                d.update(value=row.get('eval'),estimate=score(row),pv=row.get('pv',[])[:14])
                out.append(d)
                if not d['miss'] or len(out)>=3:break
            return dict(p=p.hex(),options=out)
        finally:u.close()
def pick(x):
    return min(x['options'],key=lambda d:(bool(d['miss']),d['estimate']>35-len(x['p'])//2, (d['estimate'] if d['estimate']<150 else 40)+0.55*len(d['miss']),d['estimate']))
def pilot():
    checks();f=faster();docs=read(U/'scout.json')
    with mp.get_context('fork').Pool(12,maxtasksperchild=10) as pool:
        rows=pool.map(options,[(bytes.fromhex(x['path']),x['rows'],0) for x in docs],chunksize=1)
        atomic(U/'level6.json',rows)
        jobs={};second=[]
        for x in rows:
            p=bytes.fromhex(x['p']);act=pick(x)
            print(seq(p),[(co(d['b']),d['value'],len(d['miss'])) for d in x['options']],'best',co(act['b']),flush=True)
            for w in act['miss']:
                q=p+bytes([act['b'],w]);jobs[rt(q)]=(q,None,1750 if co(q[1])=='F10' else 1150)
        print('JOBS',len(jobs),flush=True)
        for r in pool.imap_unordered(options,list(jobs.values()),chunksize=1):
            second.append(r)
            if len(second)%10==0:print('PROBED',len(second),flush=True)
        atomic(U/'level8.json',second)
        print('LEVEL8',Counter((pick(x)['estimate']<100,len(pick(x)['miss'])) if x['options'] else (False,-1) for x in second),flush=True)
if __name__=='__main__':pilot()
