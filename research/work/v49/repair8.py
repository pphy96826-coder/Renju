"""Bounded tactical and native search on the exact width-eight frontier. First rank wins in a shared WAL."""
from cascade49 import *
import shape45,tempfile,sqlite3
STORE=J8/'extras.sqlite'
def start_db():
    with sqlite3.connect(STORE,timeout=30) as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('CREATE TABLE IF NOT EXISTS extra(h text,a blob,ord blob,path blob,method text, PRIMARY KEY(h,a)) WITHOUT ROWID')
        db.execute('CREATE TABLE IF NOT EXISTS profile(id text PRIMARY KEY)')
        db.execute('INSERT OR IGNORE INTO profile VALUES (?)',(ident8(),))
        require(db.execute('select * from profile').fetchall()==[(ident8(),)],'profile mismatch')
    db.close()
def load_forest():
    m,idx=guard8();f=Forest(m);f.top();f.propagate()
    old=read(J8/'base/index.json')
    require(old['expanded']==len(f.ready) and old['profile']==ident8() and len(f.maximal)==old['roots'],'base drift')
    for h in ROOTS:
        frozen=read(MAIN/(h+'-progress.json'))['ranks']
        for k,ws in frozen.items():
            key=(h,bytes.fromhex(k))
            if key in f.rank:require(f.rank[key][:len(ws[:8])]==ws[:8],'prior split')
            elif ws:f.rank[key]=ws
    return f
class Local8(Batch8):
    def __init__(self,folder):
        super().__init__();self.native=RecoveryNative(Path(folder)/'private8');self.native.e.game_ply_cap=35
        self.db=sqlite3.connect(STORE,timeout=35,isolation_level=None)
        self.db.execute('PRAGMA synchronous=NORMAL')
        self.memo={};self.negative=set();self.ranked={};self.hints=defaultdict(dict);self.failed=set();self.lines=defaultdict(list)
    def close(self):
        self.db.close();self.native.close();super().close()
    def rank8(self,p,b):
        a=p+bytes([b]);k=rt(a)
        if k in self.ranked:return self.ranked[k]
        old=forest.rank.get(k,[])
        if len(old)>=8:return old[:8]
        frozen=self.db.execute('SELECT ord FROM extra WHERE h=? AND a=?',k).fetchone()
        if not frozen:
            ws,method=self.rank(p,b,old)
            if len(ws)!=8:return []
            self.db.execute('INSERT OR IGNORE INTO extra VALUES(?,?,?,?,?)',(*k,bytes(ws),a,method))
            frozen=self.db.execute('SELECT ord FROM extra WHERE h=? AND a=?',k).fetchone()
            self.counts[method]+=1
        ws=list(frozen[0]);require(len(ws)==len(set(ws))==8 and ws[:len(old)]==old and not set(ws)&set(a),'stale rank')
        self.ranked[k]=ws;return ws
    def lookup(self,p):
        k=rt(p)
        return self.memo.get(k) or forest.trees.get(k)
    def direct(self,p):
        t=self.lookup(p)
        if t:return t
        k=rt(p)
        if k in self.negative or len(p)>34 or V.extends_white_five(p):return
        self.negative.add(k);self.counts['tactics']+=1
        a=bytes(sorted(p[::2]));tips=[[b] for b in shape45.fives(p)]
        tips.extend([b] for b,_,_ in shape45.shapes(p[:-1]) if b!=p[-1])
        opts=tips+self.lines[a][:6]
        hints=[s for s in opts if admissible(p,s,self.pins)]
        line=self.r.ask(p,lines=hints,search=True).get('vcf')
        if line and admissible(p,line,self.pins) and V.vcf_within(self.r,p,line,35):
            t=('v',tuple(line));self.memo[k]=t;self.lines[a].append(list(line));self.counts['vcf']+=1;return t
    def query(self,p,ms,k=3):
        self.counts['black']+=1
        for attempt in range(3):
            try:
                rows,tape=self.native.step(p,ms,k if attempt<2 else 1)
                break
            except (RuntimeError,TimeoutError,BrokenPipeError) as error:
                if isinstance(error,RuntimeError) and 'engine exited' not in str(error):raise
                self.counts['restarted']+=1;print('REOPEN',seq(p),attempt+1,str(error),flush=True)
                path=self.native.f
                with contextlib.suppress(Exception):self.native.close()
                path.unlink(missing_ok=True)
                self.native=RecoveryNative(path);self.native.e.game_ply_cap=35
                if attempt==2:
                    self.counts['deferred']+=1;return []
        for x in rows:
            pv=x['pv']
            for i in range(2,len(pv),2):
                q=p+bytes(pv[:i])
                if len(q)>34 or len(set(q))<len(q) or max(q)>=225:break
                self.hints[rt(q)].setdefault(pv[i],10000-i)
        for q,b,value,kind in tape:
            if len(q)<=34 and value>=0:self.hints[rt(q)].setdefault(b,value)
        return [r['move'] for r in rows]
    def solve(self,p,until):
        if time.monotonic()>=until or len(p)>34 or V.extends_white_five(p):return
        k=rt(p);hit=self.direct(p)
        if hit:return hit
        if len(p)==34 or k in self.failed:return
        self.counts['positions']+=1
        pin=self.pins.get(board(p));opts=[]
        if pin:opts=[pin[0]]
        else:
            h=self.hints[k];opts=sorted(h,key=h.get,reverse=True)
            if len(p)==self.depth or not opts:
                opts=list(dict.fromkeys(self.query(p,self.ms if len(p)==self.depth else max(30,self.ms//3))+opts))
        for b in opts[:3]:
            if time.monotonic()>until:break
            if b in p or not V.in_area(b,p):continue
            rr=check_action(self.r,p,b)
            if rr is None:continue
            if not rr:
                self.memo[k]=('t',b);return self.memo[k]
            ws=self.rank8(p,b)
            if len(ws)!=8:continue
            a=p+bytes([b]);children={};todo=[]
            for w in ws:
                q=a+bytes([w]);child=self.direct(q)
                if child:children[w]=child
                else:todo.append(w)
            self.edges[a]=(ws,todo)
            for w in todo:
                child=self.solve(a+bytes([w]),until)
                if not child:break
                children[w]=child
            if len(children)==8:
                self.memo[k]=('g',b,tuple(ws),children);return self.memo[k]
        self.failed.add(k)
    def issue(self,p,t):
        g=V.plan_json(p,t);ranks=required(V,g);h=rt(p)[0]
        for k,a in ranks.items():
            key=(h,bytes.fromhex(k));prior=self.ranked.get(key,forest.rank.get(key,[]))
            if len(prior)<8:
                row=self.db.execute('SELECT ord FROM extra WHERE h=? AND a=?',key).fetchone()
                if row:prior=list(row[0])
            require(a==prior[:8],'witness rank')
        n=verify(self.r,p,g,8,ranks,self.pins,35);digest=validate8(g,ranks,profile,35).hex()
        return dict(graph=g,nodes=n,digest=digest)
    def task(self,p,sec,ms):
        t0=time.monotonic();self.ms=ms;self.depth=len(p);self.edges={};self.counts=Counter();self.failed.clear()
        t=self.solve(p,t0+sec)
        proofs=[];left=[];saved=set()
        if t:proofs.append(self.issue(p,t))
        else:
            for a,(ws,todo) in sorted(self.edges.items(),key=lambda z:len(z[0])):
                if self.lookup(a[:-1]):continue
                gaps=[]
                for w in ws:
                    q=a+bytes([w]);child=self.lookup(q)
                    if not child:gaps.append(w)
                    elif child[0]=='g' and rt(q) not in saved and rt(q) not in forest.trees and len(proofs)<12:
                        proofs.append(self.issue(q,child));saved.add(rt(q))
                if len(a)==len(p)+1 or len(gaps)==1:left.append(dict(after=a.hex(),order=ws,missing=gaps))
        return dict(path=p.hex(),closed=bool(t),proofs=proofs,gaps=left,counts=dict(self.counts),seconds=time.monotonic()-t0)
def run8(batch):
    name,group,sec,ms=batch;f=directory/(name+'.json.gz')
    if f.exists():return stats8(json.loads(gzip.decompress(f.read_bytes()))['items'])
    outcomes=[]
    with tempfile.TemporaryDirectory(dir=J8) as td:
        u=Local8(td)
        try:
            for p in group:
                if not live8():return Counter()
                outcomes.append(u.task(p,sec,ms))
        finally:u.close()
    data=gzip.compress(js(dict(profile=profile.hex(),items=outcomes)).encode(),compresslevel=4,mtime=0)
    tmp=f.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(f)
    return stats8(outcomes)
def stats8(items):
    return Counter(tried=len(items),solved=sum(x['closed'] for x in items),proofs=sum(len(x['proofs']) for x in items),nodes=sum(t['nodes'] for x in items for t in x['proofs']),black=sum(x['counts'].get('black',0) for x in items))
def work8(f,todo,label,w,secs,ms,n):
    global forest,profile,directory
    forest=f;profile=bytes.fromhex(ident8());directory=J8/label;directory.mkdir(exist_ok=True)
    with (J8/'solver.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        start_db();t0=time.monotonic();c=Counter()
        meta=dict(profile=profile.hex(),worker_count=w,sec=secs,ms=ms,chunk=n,paths=[p.hex() for p in todo])
        pf=directory/'plan.json'
        if pf.exists():require(read(pf)==meta,'plan changed')
        else:atomic(pf,meta)
        jobs=[(str(i),todo[i:i+n],secs,ms) for i in range(0,len(todo),n)]
        print('QUEUE',label,len(todo),len(jobs),flush=True)
        with mp.get_context('fork').Pool(w,maxtasksperchild=12) as pool:
            for i,r in enumerate(pool.imap_unordered(run8,jobs,chunksize=1)):
                c.update(r)
                if i%10==0 or i+1==len(jobs):print('SEARCH',label,round(time.monotonic()-t0,2),dict(c),flush=True)
                if not live8():break
        atomic(directory/'summary.json',dict(stats=c,seconds=time.monotonic()-t0,complete=c['tried']==len(todo)))
if __name__=='__main__':
    f=load_forest();todo=f.frontier()
    require([p.hex() for p in todo]==read(J8/'base/frontier.json')['paths'],'order')
    work8(f,todo[:72],'probe',12,1.8,160,3)

