"""All-point verification on individual branches one turn further up at black 9."""
from parent45 import *
HOUSE=SHELF/'proved'
def domain(r):
    p=PRE[:-1];b=PRE[-1];pin=V.proof_pins(True)
    require(reachable(p,r,pin) and V.in_area(b,p) and (not pin.get(board(p)) or pin[board(p)][0]==b),'wrong prefix')
    rs=check_action(r,p,b)
    require(rs and len(rs)==217 and set(rs)==set(range(226))-set(PRE),'bad legal set')
    return set(rs)-{225}
def commit(w,t,via):
    q=PRE+bytes([w])
    t=json.loads(js(t))
    doc=compile_doc(q,t)
    n=cl.verify(doc,True);h=sha(cl.js(doc)).hex()
    obj=dict(path=seq(q),w=w,nodes=n,digest=h,via=via,verified=True,first=co(t['black']) if 'black' in t else 'VCF')
    obj['sha256']=pack(t,HOUSE/(str(w)+'.json.gz'))
    atomic(HOUSE/(str(w)+'.json'),obj)
    return n
def load(w):
    obj=read(HOUSE/(str(w)+'.json'))
    raw=(HOUSE/(str(w)+'.json.gz')).read_bytes()
    require(obj['w']==w and obj['path']==seq(PRE+bytes([w])) and obj['verified'] and sha(raw).hex()==obj['sha256'],'proof source')
    return json.loads(gzip.decompress(raw))
def exists(w):return (HOUSE/(str(w)+'.json')).is_file()
class ParentSolve(Solve):
    def __init__(self,e,w,seconds):
        self.engine=e;self.q=PRE+bytes([w])
        self.seeds={};self.moves={};self.good={};self.hints={};self.vc={};self.dead=time.monotonic()+seconds
        self.stat=collections.Counter();self.tried=[];self.score={};self.w=w
        source=SHELF/('scout-'+co(w)+'.json')
        actions=read(source) if source.is_file() else []
        pp=[moves(it['b'])[0] for it in actions if it['n']<=16]
        self.moves[board(self.q)]=list(dict.fromkeys([v for v in moves('H6 J7 H5') if v not in self.q]+pp))
        for it in actions:
            if not it['pv']:continue
            line=moves(it['pv'])
            for j in range(2,len(line),2):
                self.hints.setdefault(board(self.q+line[:j]),line[j])
    def try_one(self):
        q=self.q;key=board(q)
        choices=self.moves[key]
        history=[]
        for i,m in enumerate(choices):
            start=time.monotonic();remain=self.dead-start
            if remain<=0 or not running():break
            self.moves[key]=[m]
            t=self.expand(q,start+min(remain,remain/(len(choices)-i)*1.35))
            history.append(dict(first=co(m),seconds=round(time.monotonic()-start,3),tried=self.tried[-3:],nodes=self.stat['nodes']))
            if t:return t,history
        return None,history
def work(args):
    w,seconds,folder=args
    if exists(w) or not running() or w==BASE[-1]:return
    C.init()
    try:
        q=PRE+bytes([w])
        require(w in domain(C.judge) and not V.extends_white_five(q),'unreachable')
        with tempfile.TemporaryDirectory(dir=A) as td:
            e=RecoveryNative(Path(td)/'parent.tape')
            try:
                e.e.game_ply_cap=35
                s=ParentSolve(e,w,seconds)
                if C.pins.get(board(q)):s.moves[board(q)]=[C.pins[board(q)][0]]
                t,items=s.try_one()
            finally:e.close()
        n=commit(w,t,'search') if t else 0
        atomic(folder/(str(w)+'.json'),dict(w=w,move=co(w),stats=dict(s.stat),nodes=n,items=items))
        print('PARENT',co(w),n,dict(s.stat),flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    HOUSE.mkdir(exist_ok=True)
    with (SHELF/'entry.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        folder=SHELF/sys.argv[1];folder.mkdir(exist_ok=False)
        jobs=[(x,int(sys.argv[2]),folder) for x in moves(' '.join(sys.argv[3:]))]
        with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(work,jobs,chunksize=1)
        print('DONE')

