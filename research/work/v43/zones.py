"""Exact finite response classes for the active DAG. Unchecked moves stay missing."""
from graph43 import *
import multiprocessing as mp,fcntl
import coverage as C
import rescue
from certify import verify as replay
def sweep(slot,count,budget):
    db=Graph();C.init();tot=collections.Counter()
    start=time.monotonic()
    try:
        work=db.db.execute("""SELECT b.pos,b.path,c.ord,c.witness FROM backlog b JOIN coverage c
            ON b.profile=c.profile AND b.pos=c.pos WHERE b.profile=? AND b.status='ready' AND length(c.witness)=32
            ORDER BY length(b.path),b.pos,c.witness""",(db.id,)).fetchall()
        processed=set()
        for key,a,order,h in work:
            if key[0]%count!=slot or key in processed:continue
            if time.monotonic()>start+budget or not room():break
            processed.add(key)
            leaves=db.db.execute("""SELECT w.kind,w.data FROM edge e JOIN witness w ON e.child=w.id WHERE e.parent=?""",(h,)).fetchall()
            require(len(leaves)==len(order) and len(order)==db.width,'missing leaf')
            lines=[]
            for kind,raw in leaves:
                if kind=='vcf':lines.append(json.loads(raw)['vcf'])
                if kind=='terminal':lines.append([json.loads(raw)['black']])
            z=C.cover(dict(path=a.hex(),order=list(order),lines=lines))
            z=rescue.rescue(z)
            z["hits"]=[[list(t),m] for t,m in z["hits"]]
            n=replay(z)
            inside,outside,miss=[int(z[k],16) for k in ('inside','outside','missing')]
            db.set_zone(a,inside,outside,bits(order),[(t,int(m,16)) for t,m in z['hits']])
            tot.update(boards=1,extra=(inside|outside).bit_count(),checked=n,inside=(inside&~miss).bit_count(),
                outside=(outside&~miss).bit_count(),groups=len(z['hits']),missing=miss.bit_count(),
                all_extra=int(not miss),forcing=int(z['kind']=='forced'))
            if tot['boards']%100==0:print(slot,dict(tot),flush=True)
        return dict(tot)
    finally:db.close()
if __name__=='__main__':
    with (Y/'zones.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        num=6;t=time.monotonic()
        with mp.get_context('fork').Pool(num) as pool:
            rows=pool.starmap(sweep,[(i,num,int(sys.argv[1])) for i in range(num)])
        a=collections.Counter()
        for row in rows:a.update(row)
        require(a['checked']+a['missing']==a['extra'],'coverage')
        a['elapsed']=round(time.monotonic()-t,2)
        atomic(Y/('zones-'+sys.argv[2]+'.json'),dict(a));print('TOTAL',a,flush=True)


