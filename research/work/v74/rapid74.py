"""A compact search ledger. Only root exports are materialized into legacy certificates."""
from root74 import *
from route63 import prepare63
import sqlite3
import plan55
from contextlib import suppress
from seal73 import restore as restore_leaf
import pickle,os
from multiprocessing.util import Finalize
from collections import Counter,defaultdict
def warmbase():
    f,qs=baseline()
    with local70() as u:
        # Import only first-seen archived rankings, preserving every already frozen prefix.
        with sqlite3.connect(DB74,timeout=35) as dst:
            for root,n in [(HOME65,'pivots'),(HOME65,'archive'),(HOME64,'jump'),(HOME63,'search')]:
                file=root/(n+'.sqlite')
                if not file.exists():continue
                with sqlite3.connect(file.as_uri()+'?mode=ro',uri=True) as src:
                    require(src.execute('select * from profile').fetchall()==[(ident8(),)],'archived profile')
                    rows=[]
                    for h,k,order,p,kind in src.execute('select * from extra'):
                        prev=f.rank.get((h,k),[])[:8]
                        if len(prev)>=8 or list(order[:len(prev)])!=prev:continue
                        require(len(order)==8 and rt(p)==(h,k),'bad archive')
                        rows.append((h,k,order,p,'v74-'+kind))
                    dst.executemany('insert or ignore into extra values (?,?,?,?,?)',rows);dst.commit()
                src.close()
            supplements(f)
        w=prepare63(f,u)
        skipped=Counter()
        def ingest(folder):
            for doc in pack(str(folder)):
                for x in doc['proofs']:
                    g=x['graph'];h=bytes(g['path'])[:2].hex();reg=required(V,g)
                    if any(f.rank.get((h,bytes.fromhex(k)),[])[:8]!=v for k,v in reg.items()):
                        skipped['archived_proofs']+=1;continue
                    registers(f,[x])
                for d in doc['gaps']:
                    a=bytes.fromhex(d['a']);k=rt(a[:-1]);b=a[-1]
                    if f.rank.get(rt(a),[])[:8]!=d['ws']:skipped['archived_actions']+=1;continue
                    r=[d['value'],len(d['miss']),1,[],tuple(d['miss'])]
                    z=w.actions.setdefault(k,{})
                    if b not in z or (r[1],r[0])<(z[b][1],z[b][0]):z[b]=r
        for root in [HOME63,HOME64,HOME65]:
            for name in read(root/'joint.json')['inputs']:ingest(root/name)
        for name in read(HOME66/'complete.json')['labels']:ingest(HOME66/name/'children')
        print('skipped',skipped,flush=True)
        f.trees.update(u.memo)
    # The archive is positive-only. A best action is only a proposal, never a proof.
    print('ARCHIVE',len(w.actions),len(f.trees),flush=True)
    return f,qs,w.actions

class Rapid(ShortWorker):
    # Native tactical work first. Frontier search only needs one digest per exact short strategy.
    def remember(self,p):
        self.raw.setdefault(rt(p),p)
    def lookup(self,p):
        self.remember(p);return super().lookup(p)
    def tryaction(self,p,b,v):
        self.remember(p)
        d=super().tryaction(p,b,v)
        if d and d.get('terminal'):self.memo[rt(p)]=('t',b)
        return d
    def direct(self,p):
        self.remember(p)
        hit=self.lookup(p)
        if hit:return hit
        if time.monotonic()<self.end-.012:
            old=self.cap
            try:
                self.cap=4000 if len(p)<12 else 10000
                found=self.probe70(p,self.end)
            finally:self.cap=old
            if found:return found
            # A larger search remains available for unproved positions on the actual descent.
            self.tried70.discard(rt(p))
        return super().direct(p)
    def probe(self,p,ms):
        rows=super().probe(p,ms)
        for x in rows:
            self.rated.append([p.hex(),x['move'],x.get('eval'),x.get('pv',[])])
        return rows
    def rapid(self,p,seconds):
        self.raw={};self.memo={};self.negative=set();self.rated=[]
        self.tried70=set();self.checked=set();self.leaves70=[];self.exports70=[]
        self.visited=set();self.calls=0;self.edges={};self.failed=set()
        self.counts=Counter();self.depth=len(p);self.ms=1200;self.suggest={}
        t=time.monotonic();self.end=t+seconds
        found=self.solve(p,self.end)
        if found:self.memo[rt(p)]=found
        data=[];acts=[]
        for a,d in self.edges.items():
            q=a[:-1];self.remember(q)
            for w in d['ws']:self.remember(a+bytes([w]))
            if self.lookup(q):continue
            miss=[w for w in d['ws'] if not self.lookup(a+bytes([w]))]
            acts.append([a.hex(),d['ws'],d['estimate'],miss])
        for k,x in self.memo.items():
            if k not in self.raw:continue
            q=self.raw[k]
            if isinstance(x,Short):row=['s',x.token]
            elif x[0]=='g':row=['g',x[1],list(x[2])]
            else:row=list(x)
            data.append([q.hex(),row])
        return dict(p=p.hex(),closed=bool(found),elapsed=round(time.monotonic()-t,4),
            counts=dict(self.counts),records=data,edges=acts,profile=ident8(),version=mate.VERSION,ratings=self.rated)

def initworker():
    global worker,folder
    folder=tempfile.TemporaryDirectory(dir=D74)
    worker=Rapid(folder.name)
    Finalize(None,worker.close,exitpriority=15)
def perjob(pair):
    p,sec=pair;require(live74(),'stopped')
    dest=outdir/(p.hex()+'.gz')
    if dest.exists():return p.hex(),None
    doc=worker.rapid(p,sec)
    payload=gzip.compress(js(doc).encode(),compresslevel=3,mtime=0)
    tmp=dest.with_suffix('.tmp');tmp.write_bytes(payload);tmp.replace(dest)
    return p.hex(),(doc['closed'],len(doc['records']),len(doc['edges']),doc['counts'].get('short_hits',0))
def packrapid(target):
    for h,sec in read(target/'jobs.json'):
        doc=json.loads(gzip.decompress((target/(h+'.gz')).read_bytes()))
        require(doc['p']==h and doc['profile']==ident8() and doc['version']==mate.VERSION,'bad header')
        yield doc

def rapidbatch(folder,jobs,n):
    global outdir
    outdir=folder;folder.mkdir(exist_ok=True)
    require(len(jobs)>0 and len(jobs)==len(set(rt(q) for q,s in jobs)),'duplicate')
    spec=[[p.hex(),t] for p,t in jobs]
    if (folder/'jobs.json').exists():require(spec==read(folder/'jobs.json'),'changed inputs')
    else:atomic(folder/'jobs.json',spec)
    print('LAUNCH',folder.name,n,len(jobs),Counter(len(q) for q,t in jobs),flush=True)
    t0=time.monotonic()
    for trial in range(3):
        try:
            with mp.get_context('fork').Pool(min(n,len(jobs)),initializer=initworker,maxtasksperchild=14) as pool:
                for h,z in pool.imap_unordered(perjob,jobs):
                    if z:print('T',h,*z,flush=True)
            break
        except (TimeoutError,RuntimeError,BrokenPipeError) as e:print('retry',e,flush=True);require(live74(),'stop')
    counts=Counter()
    for doc in packrapid(folder):
        counts.update(doc['counts']);counts['done']+=doc['closed'];counts['records']+=len(doc['records'])
    atomic(folder/'complete.json',dict(seconds=time.monotonic()-t0,counts=counts))
    print('END',folder.name,round(time.monotonic()-t0,2),dict(counts),flush=True)
if __name__=='__main__':
    f,qs,acts=warmbase()
    print('WARMED',len(acts),flush=True)
    rapidbatch(D74/'probe',[(p,4) for p in qs[:5]],5)
