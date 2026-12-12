"""Cache deterministic single-action dual-referee replies. Never caches a search or a verdict on a graph."""
import sys,os,hashlib,json,gzip,time,collections,contextlib,fcntl,multiprocessing as mp
from pathlib import Path
D=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D.parent/'graph-v43'/'src'))
from jobs import *
from stage import PASS
SOURCE=Y/'end-5'/'checkpoint'
def stamp():
    import positions,stage,source_h8_area_v11 as area
    return dict(profile=spec(4,35),schema=1,files={p.name:sha(p.read_bytes()).hex() for p in
        [Path(m.__file__) for m in (stage,positions,V,area)]+[Path(positions.CHECK),Path(__file__)]})
def ok():return room() and not (D/'STOP').exists()
def key(p,kw):
    if not isinstance(p,bytes) or len(p)>34 or len(p)%2 or any(v>=225 for v in p):return
    if set(kw)=={'black'} and type(kw['black'])==int and 0<=kw['black']<225:
        return p.hex()+'b:'+str(kw['black'])
    if set(kw)=={'lines'} and len(kw['lines'])==1:
        t=kw['lines'][0]
        if t and all(type(v)==int and 0<=v<225 for v in t):return p.hex()+'v:'+bytes(t).hex()
def positive(p,kw,ans):
    if 'error' in ans:return False
    if 'black' in kw:
        if ans.get('terminal')==1:return True
        replies=ans.get('replies',[])
        return len(replies)==225-len(p) and set(replies)==((set(range(225))-set(p)-{kw['black']})|{PASS})
    return ans.get('vcf')==list(kw['lines'][0])
class Replay:
    def __init__(self,raw,table,record=False):
        self.raw=raw;self.pipe=raw.pipe
        self.table=table;self.delta={} if record else None
        self.count=collections.Counter()
    def ask(self,p,**kw):
        k=key(p,kw)
        if k is not None and k in self.table:
            self.count['hits']+=1;return json.loads(self.table[k])
        ans=self.raw.ask(p,**kw);self.count['misses']+=1
        if self.delta is not None and k is not None and positive(p,kw,ans):
            self.delta[k]=js(ans)
        return ans
def name(h):return D/('proof-'+h+'.json.gz')
def load_table(h):
    meta=read(D/'cache.json')
    require(meta['stamp']==stamp(),'stale cache signature')
    raw=name(h).read_bytes()
    require(sha(raw).hex()==meta['parts'][h]['sha256'],'cache digest')
    rows=json.loads(gzip.decompress(raw))
    require(len(rows)==meta['parts'][h]['entries'],'cache size')
    return rows
def inputs(h):
    f=SOURCE/('width-v21/'+h+'-progress.json')
    require(sha(f.read_bytes()).hex()==read(SOURCE/'hashes.json')['width-v21/'+h+'-progress.json'],'checkpoint')
    current=read(f)
    require(current['width']==4 and current['max_ply']==35,'width')
    for kind in ['shallow','partials']:
        for g in sorted(current[kind].values(),key=lambda g:-len(g['nodes'])):
            yield kind,g,current['ranks']
    for row in read(Y/'selected-proofs.json'):
        if row['cap']==35 and bytes(row['graph']['path'])[:2].hex()==h:
            yield 'task',row['graph'],row['ranks']
    pack=(X/('library-'+h+'.json.gz')).read_bytes()
    require(sha(pack).hex()==read(X/('library-'+h+'.json'))['sha256'],'library')
    lib=json.loads(gzip.decompress(pack))['pool']
    anchors=read(X/('library-'+h+'.json'))['samples']
    for item in anchors:
        p=moves(item['path'])
        g,_=lib[board(p).hex()]
        yield 'library',g,required(V,g)
def build(h):
    start=time.monotonic();raw=Referee();rep=Replay(raw,{},True)
    cnt=collections.Counter();pins=V.proof_pins(True)
    try:
        for kind,g,ranks in inputs(h):
            require(ok(),'STOP or disk')
            p=bytes(g['path'])
            require(p[:2].hex()==h,'wrong root')
            rep.delta.clear()
            try:n=verify(rep,p,g,4,ranks,pins,35)
            except ValueError as err:
                if 'rank' not in str(err) and 'prefix' not in str(err):raise
                cnt['incompatible']+=1;continue
            rep.table.update(rep.delta)
            cnt[kind]+=1;cnt['checked_nodes']+=n
        require(cnt['checked_nodes']>0,'no accepted inputs')
        data=gzip.compress(js(rep.table).encode(),compresslevel=3,mtime=0)
        tmp=name(h).with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(name(h))
        report=dict(**cnt,**rep.count,entries=len(rep.table),sha256=sha(data).hex(),seconds=round(time.monotonic()-start,3))
        atomic(D/('part-'+h+'.json'),report);print(h,js(report),flush=True);return h,report
    finally:raw.close()
@contextlib.contextmanager
def replaying(s):
    if s.r is s.cache44 or not s.cache44:
        yield;return
    r=s.r
    try:
        require(s.cache44.raw is r and s.width==4 and s.max_ply==35,'worker changed')
        s.r=s.cache44
        yield
    finally:s.r=r
def attach(base):
    class Cached(base):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.cache44=Replay(self.r,load_table(self.tag))
        def exact_prior(self,p):
            with replaying(self):return super().exact_prior(p)
        def preload44(self):
            secs=self.dfpn_secs
            try:
                self.dfpn_secs=0
                with replaying(self):super().before()
            finally:self.dfpn_secs=secs
        def before(self):
            require(self.dfpn_secs==0,'use scheduler for production')
            self.preload44()
        def done(self):
            V.report(dict(event='v44-cache',root=seq(self.p),counts=dict(self.cache44.count)))
            super().done()
    return Cached
if __name__=='__main__':
    with (D/'build.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        a=stamp()
        require(not (D/'cache.json').exists(),'existing cache')
        with mp.get_context('fork').Pool(4) as pool:parts=dict(pool.map(build,ROOTS))
        require(a==stamp(),'changed code')
        atomic(D/'cache.json',dict(stamp=a,parts=parts))
        print('COMPLETE',sum(v['entries'] for v in parts.values()))
