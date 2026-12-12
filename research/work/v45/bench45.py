"""Same checkpoint and cases, compare just the two online lookup/search paths.
Exclude DF-PN startup and offline precomputation. Only the immutable snapshot may be queried."""
import sys
from pathlib import Path
A=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(A.parent/'solver-v44'/'src'))
from proof44 import *
from live43 import *
import live43,control
class ReadGraph(Graph):
    def __init__(self,width,cap):
        self.width=width;self.cap=cap;self.spec=spec(width,cap)
        self.id=sha(js(self.spec).encode());self.pins=V.proof_pins(True)
        self.db=sqlite3.connect((Y/'snapshot.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
        require(self.db.execute('select count(*) from profile where id=?',(self.id,)).fetchone()[0]==1,'profile')
    def transaction(self):raise ValueError('attempted benchmark write')
class Timings:
    def __init__(self,s):
        self.stack=[]
        self.reset()
        for fn in ('options','_lookup','last_three','_check','xfer','exact_prior','phase_search','native_forcing_tape','cheap_children','get_rank','save','probe','deepen','beats','starts','requery_after_failed_lines','hold'):
            self.wrap(s,fn)
        for who,call,name in ((s.r,'ask','judge'),(s.engine,'step','black'),(s.native_white,'query','white')):
            self.wrap(who,call,name)
        if hasattr(s,'graph'):
            for fn in ('fetch','zone','unpack','options'):
                self.wrap(s.graph,fn,'db_'+fn)
    def reset(self):
        self.tot=collections.Counter()
        self.count=collections.Counter()
        self.native=[]
    def wrap(self,obj,fn,name=None):
        if not hasattr(obj,fn):return
        origin=getattr(obj,fn)
        def run(*args,**kw):
            tag=name or fn
            if name=='judge':
                tag+='_'+('search' if kw.get('search') else 'black' if 'black' in kw else 'lines')
            self.stack.append(0)
            a=time.monotonic()
            try:return origin(*args,**kw)
            finally:
                dt=time.monotonic()-a
                self.tot[tag]+=dt-self.stack.pop()
                self.count[tag]+=1
                if self.stack:self.stack[-1]+=dt
                if tag in ('black','white'):
                    self.native.append([tag,args[0].hex(),round(dt,5),kw.get('ms',args[1] if len(args)>1 else 0)])
        setattr(obj,fn,run)
from index45 import Indexed,runtime
class Fast(Indexed,ReadGraph):pass
def work(h):
    root=bytes.fromhex(h);log=[]
    for tag in (['v44','v45'] if (ROOTS.index(h)%2==0) != reverse else ['v45','v44']):
        V.RUN=MAIN;N.STATE=oldstate
        live43.Graph=Fast if tag=='v45' else ReadGraph
        with tempfile.TemporaryDirectory(dir=Y) as tmp:
            folder=Path(tmp)
            old=control.install_copy(folder,h)
            startinit=time.monotonic()
            s=classes[tag](root,4,110,1000)
            s.trace=folder/'trace.json';s.dfpn_secs=0;s.flush_enabled=False
            try:
                s.before()
                init=time.monotonic()-startinit;m=Timings(s)
                for label in ('focus','split'):
                    data=read(X/(label+'-'+h+'.json'));a=moves(data['prefix'])
                    order=s.frozen[board(a).hex()][:4]
                    require([co(w) for w in order]==data['order'],'case prefix')
                    for w in order:
                        require(ok() and not (A/'STOP').exists(),'STOP');q=a+bytes([w])
                        s.deadmemo.clear();s.hole=None
                        m.reset();start=time.monotonic();s.dead=start+2
                        c=s.calls;l=s.white_queries;v=s.visits
                        t=s.memo.get(board(q)) or s.phase_search(q,(36-len(q))//2)
                        secs=time.monotonic()-start
                        n=0;stats={k:round(x,6) for k,x in m.tot.items()};count=dict(m.count)
                        if t:n=verify(s.r,q,V.plan_json(q,t),4,s.frozen,s.h,35)
                        log.append(dict(root=h,tag=tag,kind=label,init=round(init,5),path=seq(q),seconds=round(secs,5),nodes=n,
                             visits=s.visits-v,stats=stats,counts=count,native=m.native,calls=s.calls-c,white=s.white_queries-l))
                require(all(s.frozen.get(k,[])[:len(v)]==v for k,v in old['ranks'].items()),'rank changed')
            finally:s.exports.clear();s.done()
    print(h,"done",flush=True);return log
if __name__=='__main__':
    with (A/'bench.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        reverse='--reverse' in sys.argv
        ix=read(A/'index.json');require(ix['passed'] and ix['runtime']==runtime(),'index validation')
        control.CHECKPOINT,=Y.glob('before-5-*')
        oldstate=N.STATE
        classes={'v44':attach(configure()),'v45':attach(configure())}
        warm=False
        live43.Graph=ReadGraph
        with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:
            logs=sum(pool.map(work,ROOTS,chunksize=1),[])
        counts={};sets={}
        for tag in classes:
            d=[i for i in logs if i['tag']==tag]
            require(len(d)==len({x['path'] for x in d})==32,'case count')
            sets[tag]={i['path'] for i in d if i['nodes']}
            counts[tag]={k:round(sum(i[k] for i in d),5) for k in ('seconds','visits','calls','white')}
            counts[tag]['initialization']=round(sum(next(j['init'] for j in d if j['root']==h) for h in ROOTS),5)
            counts[tag]['solved']=len(sets[tag])
        result=dict(checkpoint=control.CHECKPOINT.name,snapshot=read(Y/'closure.json')['snapshot'],budget=2,
            results=counts,onlyOLD=sorted(sets['v44']-sets['v45']),onlyNEW=sorted(sets['v45']-sets['v44']),logs=logs)
        result['reverse']=reverse
        atomic(A/('bench45'+('-warm' if warm else '')+('-reverse' if reverse else '')+'.json'),result);print(counts,result['onlyOLD'],result['onlyNEW'])





