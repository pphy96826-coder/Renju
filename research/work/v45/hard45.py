"""Turn native Black suggestions into all-empty-point White proofs. A score cannot close a child."""
from guide45 import *
TARGET=A/'hard'
class Solve:
    def __init__(self,e,w,seconds):
        self.engine=e;self.q=AFTER+bytes([w])
        self.seeds={board(moves(row['path'])):row['choices'] for row in read(A/('guide-'+str(w)+'.json'))}
        self.moves={};self.good={};self.hints={};self.vc={};self.dead=time.monotonic()+seconds
        self.stat=collections.Counter();self.tried=[];self.score={};self.w=w
    def leaf(self,q):
        k=board(q)
        if k not in self.vc:
            ans=C.judge.ask(q,lines=[],search=True)
            t=ans.get('vcf')
            if t and C.admissible(q,t,C.pins) and V.vcf_within(C.judge,q,t,35):self.vc[k]=dict(vcf=t)
            else:self.vc[k]=None
        return self.vc[k]
    def suggest(self,p):
        k=board(p)
        if k not in self.moves:
            if k in self.seeds:
                rows=self.seeds[k]
                opts=[x['b'] for x in rows]
            else:
                rows,_=self.engine.step(p,170 if len(p)<=19 else 98,3)
                self.stat['steps']+=1;opts=[x['move'] for x in rows]
            for row in rows:
                pv=row['pv']
                if not pv or pv[0] not in opts:continue
                for j in range(2,len(pv),2):
                    if len(set(p+bytes(pv[:j+1])))!=len(p)+j+1:break
                    self.hints.setdefault(board(p+bytes(pv[:j])),pv[j])
            pin=C.pins.get(k)
            self.moves[k]=[pin[0]] if pin else list(dict.fromkeys(fives(p)+opts+([self.hints[k]] if k in self.hints else [])))
        return self.moves[k]
    def expand(self,p,until):
        k=board(p)
        if k in self.good:return self.good[k]
        if not running() or time.monotonic()>=until or len(p)>34 or V.extends_white_five(p):return
        t=self.leaf(p)
        if t:self.good[k]=t;return t
        if len(p)==34:return
        opts=self.suggest(p)
        for idx,b in enumerate(opts[:3]):
            if time.monotonic()>=until:break
            if b>=225 or b in p or not V.in_area(b,p):continue
            rs=check_action(C.judge,p,b)
            if rs is None:continue
            if not rs:return dict(black=b,terminal='B five')
            a=p+bytes([b]);self.stat['nodes']+=1
            ends=fives(a)
            # Forcing lines only accelerate discovery. The final witness explicitly
            # includes every unblocked point and is fully replayed.
            if len(ends)==1:
                w=ends[0];gaps=[w]
                groups=[[[w],hex(((1<<225)-1)^bits(a)^bits(ends))]]
            else:
                offer=[[v] for v in ends]+[[v] for v,x,y in shapes(a)]
                z=rescue.rescue(C.cover(dict(path=a.hex(),order=[],lines=offer)))
                gaps=list(points(int(z['missing'],16)));groups=z['hits']
            if len(p)==12:
                self.tried.append(dict(b=co(b),gaps=len(gaps),moves=[co(w) for w in gaps[:18]]))
            if len(gaps)>16:continue
            sub={}
            remaining=until-time.monotonic()
            tick=time.monotonic()+(remaining*(.54 if idx==0 else .65) if len(p)==12 and idx+1<len(opts) else remaining)
            for w in sorted(gaps,key=lambda w:V.rate(w,a),reverse=True):
                q=a+bytes([w]);t=self.expand(q,tick)
                if not t:break
                sub[str(w)]=t
            if len(sub)!=len(gaps):continue
            result=dict(black=b,groups=groups,subs=sub)
            self.good[k]=result
            return result
def runhard(w):
    if (TARGET/(str(w)+'.json')).exists():return
    C.init()
    try:
        with tempfile.TemporaryDirectory(dir=A) as td:
            e=RecoveryNative(Path(td)/'hard.tape')
            try:
                e.e.game_ply_cap=35
                s=Solve(e,w,58);t=s.expand(s.q,s.dead)
            finally:e.close()
        result=dict(white=co(w),w=w,proved=False,stats=dict(s.stat),tries=s.tried)
        if t:
            doc=compile_doc(s.q,t);n=cl.verify(doc,True)
            result.update(proved=True,nodes=n,sha256=pack(t,TARGET/(str(w)+'.json.gz')),graph=sha(cl.js(doc)).hex())
        atomic(TARGET/(str(w)+'.json'),result)
        print('HARD',co(w),result['proved'],result.get('nodes'),dict(s.stat),flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    TARGET.mkdir(exist_ok=True)
    with (A/'hard.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with mp.get_context('fork').Pool(3,maxtasksperchild=1) as pool:
            pool.map(runhard,[w for w,_ in tasks()],chunksize=1)
        print('DONE')
