"""Exact indexed symmetry retrieval and deterministic replay, never modifies a stored rank or changes rules."""
import sys,os,json,time,collections,gzip,fcntl,hashlib,sqlite3
from pathlib import Path
A=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(A.parent/'solver-v44'/'src'))
from schedule44 import *
import graph43 as core,live43
SNAP=D/'sealed-6'
def running():return ok() and not (A/'STOP').exists()
OLD='SELECT w.id,p.sample FROM position p JOIN witness w ON w.pos=p.id WHERE p.orbit=? AND w.profile=? AND w.verified=1 ORDER BY w.size LIMIT 8'
# Match the original by_position traversal's tie order, including the WITHOUT ROWID primary key.
NEW="""SELECT w.id,p.sample FROM position p INDEXED BY orbit_idx
       CROSS JOIN witness w INDEXED BY by_position ON w.pos=p.id
       WHERE p.orbit=? AND w.profile=? AND w.verified=1
       ORDER BY w.size,w.pos,w.distance,w.id LIMIT 8"""
class Indexed:
    def fetch(self,r,p,ranks,rotations=True,accept_extensions=False):
        proof,kind=super().fetch(r,p,ranks,False,accept_extensions)
        if proof or not rotations:return proof,kind
        key=board(p)
        for h,q in self.db.execute(NEW,(canonical(p),self.id)):
            if board(q)==key:continue
            source=self.unpack(h,q)
            for t in MAPS[1:]:
                if board(q.translate(t))!=key:continue
                g=rotate(source,t,p,ranks)
                if g is None:continue
                try:verify(r,p,g,self.width,ranks,self.pins,self.cap)
                except ValueError:continue
                return V.from_json(g),'symmetry'
        return None,None
class IndexedGraph(Indexed,core.Graph):pass
def frozen(f=SNAP/'snapshot.sqlite3'):
    return sqlite3.connect(f.as_uri()+'?mode=ro&immutable=1',uri=True)
def corekey():return sha(js(spec(4,35)).encode())
def runtime():
    return {f.name:sha(f.read_bytes()).hex() for f in (Path(core.__file__),Path(__file__),Path(V.__file__))}
def validate():
    import statistics
    start=time.monotonic();db=frozen();key=corekey()
    try:
        require(OLD in Path(core.__file__).read_text(),'reference changed')
        require(sha((SNAP/'snapshot.sqlite3').read_bytes()).hex()==read(SNAP/'closure.json')['snapshot'],'snapshot')
        def plan(q):return [x[3] for x in db.execute('EXPLAIN QUERY PLAN '+q,(b'0',key))]
        oldplan=plan(OLD);newplan=plan(NEW)
        require('orbit_idx' in newplan[0] and 'pos=?' in newplan[1],'index plan')
        # Rebuild all results from the reference scan, sorting only by size (stable ties).
        bucket=collections.defaultdict(list);stats=collections.Counter()
        for orbit,h,p,n in db.execute("""SELECT p.orbit,w.id,p.sample,w.size FROM witness w INDEXED BY by_position
                      CROSS JOIN position p ON w.pos=p.id WHERE w.profile=? AND w.verified=1""",(key,)):
            bucket[orbit].append((h,p,n))
        for k,items in bucket.items():
            req=[t[:2] for t in sorted(items,key=lambda it:it[2])[:8]]
            actual=db.execute(NEW,(k,key)).fetchall()
            require(actual==req,'list mismatch')
            stats.update(groups=1,witnesses=len(items),ties=int(len({t[2] for t in items})<len(items)),truncated=int(len(items)>8))
        samples=list(sorted(bucket,key=lambda k:(-len(bucket[k]),k))[:36])
        for h in ROOTS:
            gaps=read(D/('gaps6-'+h+'.json'))['rows']
            ks=[canonical(moves(x['path']+' '+x['missing'])) for x in gaps]
            samples.extend(list(dict.fromkeys(k for k in ks if k not in bucket))[:10])
        timings=collections.defaultdict(list)
        for i,k in enumerate(samples):
            require(running(),'stop')
            answers=[]
            for q in [NEW,OLD] if i%2 else [OLD,NEW]:
                t=time.perf_counter_ns();rows=db.execute(q,(k,key)).fetchall()
                timings['new' if q==NEW else 'old'].append(time.perf_counter_ns()-t)
                answers.append(rows)
            require(answers[0]==answers[1],'query mismatch')
        # Repeat the cheap query over the whole same set to avoid overstating cold-page effects.
        fast=[]
        for i in range(10):
            a=time.perf_counter_ns()
            for k in samples:db.execute(NEW,(k,key)).fetchall()
            fast.append((time.perf_counter_ns()-a)//len(samples))
        metrics={k:dict(median_us=statistics.median(t)/1e3,total_ms=sum(t)/1e6) for k,t in timings.items()}
        info=dict(counts=dict(stats),profile=key.hex(),runtime=runtime(),snapshot=read(SNAP/'closure.json')['snapshot'],
                   plans=[oldplan,newplan],direct=len(samples),miss=sum(k not in bucket for k in samples),times_ns=dict(timings),
                   metrics=metrics,repeated_ns=fast,elapsed=time.monotonic()-start,passed=True)
        atomic(A/'index.json',info)
        print('PASS',info['counts'],len(samples),info['miss'],metrics,flush=True)
    finally:db.close()
if __name__=='__main__':validate()
