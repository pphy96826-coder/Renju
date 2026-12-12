"""Second-pass template selection, with opponent-specific native continuation hints."""
from mend45 import *
class Adapt(ParentSolve):
    def suggest(self,p):
        k=board(p)
        if k not in self.moves:
            if len(p)<=14:
                rows,_=self.engine.step(p,760 if len(p)==12 else 355,4)
                self.seeds[k]=[dict(b=r['move'],pv=r['pv']) for r in rows]
            opts=super().suggest(p)
            if k in self.hints and not C.pins.get(k):
                opts=list(dict.fromkeys(fives(p)+[self.hints[k]]+opts))
            self.moves[k]=opts
        return self.moves[k]
def work2(w):
    if not running() or exists(w):return
    q=PRE+bytes([w]);C.init()
    try:
        start=time.monotonic();p=Project();p.limit=start+15;chosen=None;n=0
        errors=[];hist=[]
        for old,u in donors:
            chosen=p.attempt(q,u)
            if chosen:
                try:n=commit(w,chosen,'second '+co(old))
                except ValueError as ex:errors.append(str(ex))
                if n:break
        if not n and running():
            with tempfile.TemporaryDirectory(dir=A) as td:
                e=RecoveryNative(Path(td)/'second.tape')
                try:
                    e.e.game_ply_cap=35
                    s=Adapt(e,w,55);k=board(q);s.good.update(p.memo)
                    rows,_=e.step(q,1600,6)
                    opts=[]
                    for r in rows:
                        b=r['move'];line=r['pv']
                        for j in range(2,len(line),2):
                            s.hints.setdefault(board(q+bytes(line[:j])),line[j])
                        if b in q or b>224 or not V.in_area(b,q) or not check_action(C.judge,q,b):continue
                        a=q+bytes([b])
                        out=rescue.rescue(C.cover(dict(path=a.hex(),order=[],lines=[[m] for m in fives(a)]+[[v] for v,x,y in shapes(a)])))
                        if int(out['missing'],16).bit_count()<=16:opts.append(b)
                    s.moves[k]=list(dict.fromkeys(opts+[m for m in moves('J7 H6 H5 I7 H7') if m not in q]))[:3]
                    if C.pins.get(k):s.moves[k]=[C.pins[k][0]]
                    chosen,hist=s.try_one()
                finally:e.close()
            if chosen:
                try:n=commit(w,chosen,'deep')
                except ValueError as ex:errors.append(str(ex))
        atomic(folder/(str(w)+'.json'),dict(w=w,coord=co(w),nodes=n,elapsed=round(time.monotonic()-start,3),history=hist,errors=errors))
        print('DEEP',co(w),n,len(p.memo),errors,flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    folder=SHELF/'second';folder.mkdir(exist_ok=True);require(not any(folder.iterdir()),"used")
    r=Referee()
    try:available=domain(r)
    finally:r.close()
    donors=[(w,load(w)) for w in moves('I10 D6 J7 H10 I7 I11 E7 J8 I8 K6')]
    jobs=sorted([w for w in available-set(moves('H7 H6 G8')) if not exists(w)],key=lambda w:(co(w) in ('I2','L5','J3'),V.rate(w,PRE)),reverse=True)
    print('START',seq(bytes(jobs)),flush=True)
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(work2,jobs,chunksize=1)
    print('DONE')

