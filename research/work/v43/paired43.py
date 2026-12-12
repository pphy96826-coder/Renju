"""Same checkpoint and cases, compare just the two online lookup/search paths.
Exclude DF-PN startup and offline precomputation. Only the immutable snapshot may be queried."""
from live43 import *
import live43,control
class ReadGraph(Graph):
    def __init__(self,width,cap):
        self.width=width;self.cap=cap;self.spec=spec(width,cap)
        self.id=sha(js(self.spec).encode());self.pins=V.proof_pins(True)
        self.db=sqlite3.connect((Y/'snapshot.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
        require(self.db.execute('select count(*) from profile where id=?',(self.id,)).fetchone()[0]==1,'profile')
    def transaction(self):raise ValueError('attempted benchmark write')
def work(h):
    root=bytes.fromhex(h);log=[]
    for tag in (['v42','v43'] if (ROOTS.index(h)%2==0) != reverse else ['v43','v42']):
        V.RUN=MAIN;N.STATE=oldstate
        with tempfile.TemporaryDirectory(dir=Y) as tmp:
            folder=Path(tmp)
            old=control.install_copy(folder,h)
            s=classes[tag](root,4,110,1000)
            s.trace=folder/'trace.json';s.dfpn_secs=0;s.flush_enabled=False
            try:
                s.before()
                for label in ('focus','split'):
                    data=read(X/(label+'-'+h+'.json'));a=moves(data['prefix'])
                    order=s.frozen[board(a).hex()][:4]
                    require([co(w) for w in order]==data['order'],'case prefix')
                    for w in order:
                        require(room(),'STOP');q=a+bytes([w])
                        s.deadmemo.clear();s.hole=None
                        start=time.monotonic();s.dead=start+2
                        c=s.calls;l=s.white_queries;v=s.visits
                        t=s.memo.get(board(q)) or s.phase_search(q,(36-len(q))//2)
                        secs=time.monotonic()-start
                        n=0
                        if t:n=verify(s.r,q,V.plan_json(q,t),4,s.frozen,s.h,35)
                        log.append(dict(root=h,tag=tag,kind=label,path=seq(q),seconds=round(secs,5),nodes=n,
                             visits=s.visits-v,calls=s.calls-c,white=s.white_queries-l))
                require(all(s.frozen.get(k,[])[:len(v)]==v for k,v in old['ranks'].items()),'rank changed')
            finally:s.exports.clear();s.done()
    return log
if __name__=='__main__':
    with (Y/'paired.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        reverse='--reverse' in sys.argv
        control.CHECKPOINT,=Y.glob('before-5-*')
        oldstate=N.STATE
        classes={'v42':live42.runner('library'),'v43':configure()}
        warm='--warm' in sys.argv
        if warm:
            import warm43
            require(read(Y/'warm43.json')['source']==warm43.ident(),'warm signature')
            classes['v43']=warm43.attach(classes['v43'])
        live43.Graph=ReadGraph
        with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:
            logs=sum(pool.map(work,ROOTS,chunksize=1),[])
        counts={};sets={}
        for tag in classes:
            d=[i for i in logs if i['tag']==tag]
            require(len(d)==len({x['path'] for x in d})==32,'case count')
            sets[tag]={i['path'] for i in d if i['nodes']}
            counts[tag]={k:round(sum(i[k] for i in d),5) for k in ('seconds','visits','calls','white')}
            counts[tag]['solved']=len(sets[tag])
        result=dict(checkpoint=control.CHECKPOINT.name,snapshot=read(Y/'closure.json')['snapshot'],budget=2,
            results=counts,only42=sorted(sets['v42']-sets['v43']),only43=sorted(sets['v43']-sets['v42']),logs=logs)
        result['warm']=warm
        atomic(Y/('paired43'+('-warm' if warm else '')+('-reverse' if reverse else '')+'.json'),result);print(counts,result['only42'],result['only43'])


