"""Frozen prefix with a private append-only supplement, shared by search shards.
For a previously unranked board accept only the first complete result from the deployed ranker."""
from root48 import *
from collections import Counter
from types import SimpleNamespace
from contextlib import contextmanager
DB=J/'select.db';OUT48=J/'proof';OUT48.mkdir(exist_ok=True)
STARTS=[('H8 G10 H7 H9 I8 J8','I7 G8'),('H8 G10 H7 I9','I7 J7'),('H8 G10 H7 F9','G7'),('H8 G9 G7 I9 F7 H7','F8'),('H8 G9 G7 I9 F7 E7','H9'),('H8 H10 G7 G8','H6'),('H8 G10 I8 G8 G7 I10','H7'),('H8 H9 I9 I7','J10')]
def make():
    db=sqlite3.connect(DB,timeout=30)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS ranking(h text,board blob,ord blob,path blob,method text,PRIMARY KEY(h,board)) WITHOUT ROWID')
    db.execute('CREATE TABLE IF NOT EXISTS proof(h text,board blob,hid text,path blob,n integer,PRIMARY KEY(h,board)) WITHOUT ROWID')
    db.commit();db.close()
def snapshot():
    rules()
    for h in ROOTS:
        f=J/(h+'.json')
        if f.exists():continue
        old=read(END/'checkpoint'/'width-v21'/(h+'-progress.json'))['ranks']
        v=read(MAIN/(h+'-progress.json'))
        require(v['width']==4 and v['max_ply']==35 and all(v['ranks'].get(k,[])[:len(ws)]==ws for k,ws in old.items()),'driver prefix')
        for k,ws in read(PUB/('candidates-'+h+'.json'))['pending'].items():
            prior=v['ranks'].get(k,[])
            require(prior[:4]==ws[:len(prior)],'rank')
            if len(prior)<4:v['ranks'][k]=ws
        atomic(f,dict(h=h,ranks=v['ranks'],choices=v['choices'],source=v['t'],profile=corekey().hex()))
class Unit:
    def __init__(self,h,td):
        self.h=h;self.r=Referee();self.g=newg();self.pins=self.g.pins
        self.db=sqlite3.connect(DB,timeout=20,isolation_level=None)
        self.db.execute('PRAGMA synchronous=NORMAL')
        frozen=read(J/(h+'.json'))
        require(frozen['profile']==self.g.id.hex(),'profile')
        self.ranks=frozen['ranks'];self.choices=frozen['choices']
        self.wh=V.Deep(V.BINDIR/'pbrain-rapfi');self.wh.game_ply_cap=35
        self.e=RecoveryNative(td/'black');self.e.e.game_ply_cap=35
        self.engine=SimpleNamespace(r=self.r,native_white=self.wh,width=4,spine=True,frozen=self.ranks,
          white_queries=0,forced_ranks=0,max_rank_nodes=50000,dead=time.monotonic()+7200)
        self.stats=Counter()
    def close(self):
        self.e.close();self.wh.close();self.g.close();self.db.close();self.r.close()
    def prior(self,a):
        k=board(a);value=self.ranks.get(k.hex(),[])
        if len(value)>=4:return value[:4]
        old=self.db.execute('SELECT ord FROM ranking WHERE h=? AND board=?',(self.h,k)).fetchone()
        if old:
            value=list(old[0]);self.ranks[k.hex()]=value
        return value
    def rank(self,a,replies):
        k=board(a);old=self.prior(a)
        if len(old)>=4:return old[:4]
        require(ok48(),'stopped')
        legal=[w for w in replies if V.in_area(w,a)]
        count=self.engine.forced_ranks
        for attempt in range(2):
            try:
                ws=V.Search.get_rank(self.engine,a,legal)
                break
            except (RuntimeError,BrokenPipeError,TimeoutError) as err:
                if not isinstance(err,(BrokenPipeError,TimeoutError)) and 'engine exited' not in str(err):raise
                self.stats['engine_restart']+=1
                with contextlib.suppress(Exception):self.wh.close()
                self.wh=V.Deep(V.BINDIR/'pbrain-rapfi');self.wh.game_ply_cap=35
                self.engine.native_white=self.wh
                self.ranks[k.hex()]=old
                if attempt:
                    print('rank-deferred',seq(a),str(err),flush=True)
                    return []
        if not ws or len(ws)!=4:
            self.ranks[k.hex()]=old
            return []
        require(ws[:len(old)]==old and len(set(ws))==4 and set(ws)<=set(legal),'invalid rank')
        method='forced' if self.engine.forced_ranks>count else 'native'
        self.stats[method]+=1
        self.db.execute('INSERT OR IGNORE INTO ranking VALUES(?,?,?,?,?)',(self.h,k,bytes(ws),a,method))
        winner=list(self.db.execute('SELECT ord FROM ranking WHERE h=? AND board=?',(self.h,k)).fetchone()[0])
        require(winner[:len(old)]==old and set(winner)<=set(legal),'supplement drift')
        self.ranks[k.hex()]=winner
        return winner
    def admissible(self,q):
        return q[:2].hex()==self.h and all(q[i] in self.prior(q[:i]) for i in range(3,len(q),2)) and reachable(q,self.r,self.pins)
    def expand(self,p,b):
        pin=self.pins.get(board(p))
        if b in p or not V.in_area(b,p) or (pin and pin[0]!=b):return
        rs=check_action(self.r,p,b)
        if rs is None:return
        if not rs:return []
        if len(p)>=34:return
        return self.rank(p+bytes([b]),rs) or None
@contextmanager
def unit(q,cls=Unit):
    with tempfile.TemporaryDirectory(dir=J) as dir:
        u=cls(q[:2].hex(),Path(dir))
        try:yield u
        finally:u.close()
def level(pair):
    path,options=pair;p=moves(path);out={}
    with unit(p) as u:
        require(u.admissible(p),'path')
        for b in moves(options):
            ws=u.expand(p,b)
            require(ws,'bad rank')
            out[co(b)]=[co(w) for w in ws]
            print(seq(p),co(b),seq(ws),flush=True)
    return path,out
if __name__=='__main__':
    rules();snapshot();make()
    with mp.get_context('fork').Pool(8,maxtasksperchild=1) as pool:items=pool.map(level,STARTS)
    atomic(J/'starts.json',dict(items))


