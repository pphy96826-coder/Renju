"""Generate sample all-empty proofs with the actual 35-ply engine, no score threshold."""
from f9 import *
class Pilot(Adapt):
    def __init__(self,e,w,seconds,b):
        self.engine=e;self.q=P7+bytes([w]);self.w=w
        self.seeds={};self.moves={};self.good={};self.hints={};self.vc={};self.dead=time.monotonic()+seconds
        self.stat=collections.Counter();self.tried=[];self.score={}
        pin=C.pins.get(board(self.q))
        if pin:require(pin[0]==b,'pin mismatch')
        self.moves[board(self.q)]=[b]
        src=OUT/'survey'/('scout-'+co(w)+'.json')
        if src.exists():
            for row in read(src):
                if row['b']!=co(b) or not row['pv']:continue
                line=moves(row['pv'])
                for j in range(2,len(line),2):self.hints.setdefault(board(self.q+line[:j]),line[j])
def one(job):
    w,b,secs=job
    if not live() or (PROOFS/(str(w)+'.json')).exists():return
    C.init()
    try:
        with tempfile.TemporaryDirectory(dir=OUT) as td:
            e=RecoveryNative(Path(td)/'pilot.tape')
            try:
                e.e.game_ply_cap=35
                s=Pilot(e,w,secs,b)
                t=s.expand(s.q,s.dead)
            finally:e.close()
        n=0;issue=None
        if t:
            try:n=store(w,t,'pilot')
            except ValueError as exc:issue=str(exc)
        atomic(folder/(str(w)+'.json'),dict(w=w,coord=co(w),first=co(b),n=n,stats=dict(s.stat),tried=s.tried,issue=issue))
        print('TRY',co(w),co(b),n,dict(s.stat),issue,flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    folder=OUT/sys.argv[1];folder.mkdir(exist_ok=False)
    r=Referee()
    try:avail=root(r)
    finally:r.close()
    jobs=[(*moves(z.replace('/',' ')),int(sys.argv[2])) for z in sys.argv[3:]]
    require(all(w in avail for w,b,_ in jobs),'outside')
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(one,jobs,chunksize=1)
    print('END')
