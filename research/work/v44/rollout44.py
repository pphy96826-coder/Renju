"""Only ask for the predicted line on a classified White point and fall back on all other points.
Run the original full bitmap verifier before committing any coverage to the online graph."""
from region44 import *
import coverage as C,rescue,certify
def classify(a,order,lines):
    domain=FULL^(bits(a)|bits(order));m=0;groups=[]
    for t in C.prefixes(lines):
        pred=family(a,t,domain^m,35,C.pins)
        if pred:
            groups.append([list(t),hex(pred)]);m|=pred
        if m==domain:break
    rest=domain^m
    if rest:
        extra=C.cover(dict(path=a.hex(),order=list(order)+list(points(m)),lines=lines))
        extra=rescue.rescue(extra)
        groups.extend([[list(t),v] for t,v in extra['hits']])
        remaining=int(extra['missing'],16)
    else:remaining=0
    inside=bits(w for w in points(domain) if V.in_area(w,a))
    z=dict(path=a.hex(),order=list(order),inside=hex(inside),outside=hex(domain^inside),missing=hex(remaining),hits=groups)
    checks=certify.verify(z)
    require(checks+remaining.bit_count()==domain.bit_count(),'leftover counts')
    return z,dict(classified=m.bit_count(),extra=domain.bit_count(),checked=checks,missing=remaining.bit_count(),complete=int(not remaining),no_fallback=int(not rest))
def process(args):
    slot,count,limit=args;start=time.monotonic();db=Graph();C.init()
    tot=collections.Counter()
    try:
        work=db.db.execute("""select b.pos,b.path,c.ord,c.witness from backlog b join coverage c
           on b.profile=c.profile and b.pos=c.pos where b.profile=? and b.status='ready' and length(c.witness)=32
           order by length(b.path),b.pos,c.witness""",(db.id,)).fetchall()
        seen=set()
        for k,a,order,h in work:
            if k[0]%count!=slot or k in seen:continue
            if not ok() or time.monotonic()-start>=limit:break
            seen.add(k);require(sha(board(a))==k and len(order)==4,'wrong candidate')
            raw=db.db.execute("""select w.kind,w.data from edge e join witness w on w.id=e.child
                where e.parent=? and w.verified=1""",(h,)).fetchall()
            require(len(raw)==4,'missing child')
            lines=[]
            for kind,b in raw:
                if kind=='vcf':lines.append(json.loads(b)['vcf'])
                if kind=='terminal':lines.append([json.loads(b)['black']])
            lines.extend([[v] for v in V.fives(a)])
            z,stats=classify(a,order,lines)
            db.set_zone(a,int(z['inside'],16),int(z['outside'],16),bits(order),[(t,int(v,16)) for t,v in z['hits']])
            tot.update(stats);tot['boards']+=1
            if tot['boards']%100==0:print(slot,dict(tot),flush=True)
        return dict(tot)
    finally:db.close()
if __name__=='__main__':
    with (Y/'zones.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        import region44
        require(sha(Path(region44.__file__).read_bytes()).hex()==read(D/'region.json')['source'] and (D/'merged.json').exists(),'scope')
        start=time.monotonic();n=5
        with mp.get_context('fork').Pool(n) as pool:rows=pool.map(process,[(i,n,int(sys.argv[1])) for i in range(n)])
        total=collections.Counter()
        for s in rows:total.update(s)
        total.update(elapsed=round(time.monotonic()-start,3))
        atomic(D/('rollout-'+sys.argv[2]+'.json'),dict(total))
        print('DONE',dict(total))
