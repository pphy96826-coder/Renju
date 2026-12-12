"""Four-call work cap on the original 32 cases. Compare identical real Rapfi replies and fresh referee work.
The paired replay deliberately excludes native compute, progress flushes and initialization."""
from shape45 import *
import shape45,live43,control,copy,bench45
class Limit(Exception):pass
orig=(N.fives,N.straight_templates,N.in_area,N.Worker.starts)
def switch(fast):
    N.fives,N.straight_templates,N.in_area,N.Worker.starts=orig
    N.fives.cache_clear();reach.cache_clear();ends.cache_clear();motifs.cache_clear()
    live43.Graph=bench45.Fast if fast else bench45.ReadGraph
    if fast:activate()
class Tape:
    def __init__(self,s,records=None):
        self.s=s;self.read=records is not None
        self.records=records if self.read else []
        self.b=s.engine.step;self.w=s.native_white.query
        s.engine.step=self.black;s.native_white.query=self.white
    def begin(self,num):self.num=num;self.n=0
    def take(self,tag,p,args,kw,func):
        if self.n>=4:raise Limit()
        key=js([self.num,self.n,tag,p.hex(),args,kw])
        self.n+=1
        if self.read:
            require(self.records,'missing engine output')
            expect,value,warm=self.records.pop(0)
            require(expect==key,'request sequence diverged '+expect[:110]+' vs '+key[:110])
            if tag=='b':
                self.s.engine.e.last_warm=warm
                self.s.engine.last_rows=value[0]
            return value
        value=func(p,*args,**kw)
        self.records.append((key,copy.deepcopy(value),getattr(self.s.engine.e,'last_warm',False)))
        return value
    def black(self,p,ms,k,excluded=()):
        return self.take('b',p,[ms,k],dict(excluded=sorted(excluded)),self.b)
    def white(self,p,k,**kw):
        if 'allowed' in kw:kw['allowed']=sorted(kw['allowed'])
        return self.take('w',p,[k],kw,self.w)
def trial(h,tag,records):
    switch(tag=='fast')
    V.RUN=MAIN;N.STATE=oldstate
    with tempfile.TemporaryDirectory(dir=A) as tmp:
        folder=Path(tmp);old=control.install_copy(folder,h)
        s=worker(bytes.fromhex(h),4,300,1000);s.trace=folder/'trace.json'
        s.dfpn_secs=0;s.flush_enabled=False;s.deep_budget=0
        try:
            s.before()
            s.saved_at=float('inf');s.last_beat=float('inf');s.saved_tx=float('inf');s.nextsave=float('inf')
            tape=Tape(s,records);cases=[]
            for kind in ('focus','split'):
                site=read(X/(kind+'-'+h+'.json'));a=moves(site['prefix'])
                order=s.frozen[board(a).hex()][:4]
                require(list(map(co,order))==site['order'],'anchor')
                for w in order:
                    q=a+bytes([w]);require(running(),'stop')
                    s.deadmemo.clear();s.hole=None;v=s.visits;s.dead=time.monotonic()+180
                    tape.begin(len(cases));stop=False
                    tic=time.perf_counter()
                    try:t=s.memo.get(board(q)) or s.phase_search(q,(36-len(q))//2)
                    except Limit:t=None;stop=True
                    dt=time.perf_counter()-tic
                    proof=None
                    if t:
                        g=V.plan_json(q,t)
                        verify(s.r,q,g,4,s.frozen,s.h,35);proof=sha(js(g).encode()).hex()
                    cases.append(dict(path=seq(q),requests=tape.n,stopped=stop,visits=s.visits-v,digest=proof,seconds=dt))
            require(all(s.frozen.get(k,[])[:len(v)]==v for k,v in old['ranks'].items()),'prefix')
            if tape.read:require(not tape.records,'unused tape')
            return cases,tape.records,sha(js(s.frozen).encode()).hex()
        finally:s.exports.clear();s.done()
def run(h):
    recorded,tape,ranks=trial(h,'record',None)
    a={}
    for tag in (['old','fast'] if ROOTS.index(h)%2==0 else ['fast','old']):
        cases,_,r=trial(h,tag,copy.deepcopy(tape))
        require(r==ranks,'ranks diverged')
        def ids(rows):return [{k:v for k,v in t.items() if k!='seconds'} for t in rows]
        require(ids(cases)==ids(recorded),'case, visit, stop, proof or order divergence')
        a[tag]=cases
    result=dict(replays=a,rank_digest=ranks,calls=len(tape),recorded=recorded)
    atomic(A/('work-'+h+'.json'),result)
    print('WORK',h,len(tape),[(k,round(sum(t['seconds'] for t in v),3)) for k,v in a.items()],flush=True)
    return result
if __name__=='__main__':
    require(read(A/'index.json')['runtime']==runtime() and read(A/'shape.json')['passed'],'preflight')
    with (A/'work.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        control.CHECKPOINT,=Y.glob('before-5-*')
        worker=attach(live43.configure());oldstate=N.STATE
        with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:parts=pool.map(run,ROOTS,chunksize=1)
        result={tag:sum(t['seconds'] for row in parts for t in row['replays'][tag]) for tag in ('old','fast')}
        result.update(calls=sum(r['calls'] for r in parts),solved=sum(bool(x['digest']) for r in parts for x in r['recorded']),passed=True)
        atomic(A/'matched.json',result);print(result)
