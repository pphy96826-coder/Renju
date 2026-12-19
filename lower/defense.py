"""Framed independent replay, durable writes and a reusable search worker.
No evidence is accepted until the claimed position AND proof are checked.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from tempfile import TemporaryDirectory, NamedTemporaryFile
from check import need, cell, Verify
import os, subprocess, hashlib, re, time, gzip

def point(s):
    s=s.upper()
    need(re.fullmatch(r'[A-O](?:[1-9]|1[0-5])',s),'invalid point '+s)
    return ord(s[0])-65+15*(15-int(s[1:]))
def encode(q):return ' '.join(map(cell,q))
def parsed(s):return tuple(map(point,s.split()))
def digest(d):return hashlib.sha256(d).hexdigest()
def atomic(p,d):
    p=Path(p)
    p.parent.mkdir(exist_ok=True,parents=True)
    with NamedTemporaryFile(dir=p.parent,delete=False)as f:
        key=Path(f.name)
        try:
            f.write(d);f.flush();os.fsync(f.fileno())
        except BaseException:
            key.unlink(missing_ok=True);raise
    key.replace(p)
def header(data):
    line,body=data.split(b'\n',1)
    v,t,n,*q=line.split()
    end,count=int(t),int(n);q=tuple(map(int,q))
    need(v in (b'H35a',b'H35b',b'H35c',b'H35w') and 2<=len(q)==count<end<=35 and
         end%2 and not count%2 and q[0]==112 and len(set(q))==count and min(q)>=0 and max(q)<225,'invalid header')
    return v,end,q,body
def raw(end,q,body):
    return ('H35c %d %d '%(end,len(q))+' '.join(map(str,q))+'\n').encode()+body

class Replay:
    def __init__(self,exe='build/replay',cross=False):
        self.exe=exe;self.cross=cross
    def __enter__(self):
        self.p=subprocess.Popen([str(self.exe),'--stream'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        return self
    def __exit__(self,*exc):
        if exc[0] and self.p.poll() is None:self.p.terminate()
        try:self.p.stdin.close()
        except BrokenPipeError:pass
        rc=self.p.wait()
        err=self.p.stderr.read().decode()
        self.p.stdout.close();self.p.stderr.close()
        if not exc[0]:need(rc==0,'checker exit '+err)
    def frames(self,total,chunks,first):
        try:
            return self._send(total,chunks,first)
        except BrokenPipeError as exc:
            msg=self.p.stderr.read().decode(errors='replace').strip()
            raise ValueError('replay rejected '+first.decode(errors='replace')+' '+(msg or str(self.p.poll()))) from exc
    def _send(self,total,chunks,first):
        if not 0<total<10**19:raise ValueError('invalid frame')
        self.p.stdin.write(str(total).encode()+b'\n')
        size=0
        for block in chunks:
            size+=len(block)
            need(size<=total,'frame too large')
            self.p.stdin.write(block)
        need(size==total,'short frame')
        self.p.stdin.flush()
        row=self.p.stdout.readline()
        if not row:raise ValueError(self.p.stderr.read().decode().strip()or 'replay failed')
        fields=row.split()
        need(fields[0]==b'PASS' and fields[6:]==first.split(),'replay desynchronization')
        return list(map(int,fields[1:6]))
    def check(self,data,expected=None,through=None):
        v,t,q,_=header(data)
        if expected is not None:
            q0=tuple(expected)
            need(q[:len(q0)]==q0 and len(q)==len(q0)+(len(q0)%2),'proof for a different prefix')
        if through is not None:need(t==through,'wrong proof depth')
        counts=self.frames(len(data),(data,),data.partition(b'\n')[0])
        if self.cross:
            a=Verify(data)
            need(a.run()==(encode(q),t),'Python checker prefix mismatch')
            need(counts==[a.nodes,a.exception,a.group,a.force,a.foul],'checker counters disagree')
        return dict(zip(('verified_nodes','explicit','grouped','white','fouls'),counts))

# Strip inherited experimental settings so unrelated shell variables cannot
# change a benchmark. A worker has one policy, horizon and search budget.
def runtime(settings):
    env=dict(os.environ)
    for k in 'MIRROR_PERMUTATION MIRROR_EXTRA_PAIR MIRROR_TOP MIRROR_FAST MIRROR_POLICY MIRROR_REPORT MIRROR_EXPORT WHITE_FIRST TAIL ORDER DROP CACHE CBITS TRACE POLICY FOLD NEAR PERSIST SLICE SLICE_K BANK ADVICE DEFER_LOG PLAN_ROOT STAGES FRESH STRICT_LADDER B_LAYERS EDGE_DEPTH B_ORDER RESET_STAGE LIVE_CEILING SPILL_EDGES WHITE_ROOT WHITE_NEXT SCOUT_N SCOUT_DIV PIVOT_LOG TRIM_EDGES EDGE_KEEP EDGE_FACTOR LOSSES UPPER_POLICY UPPER_AT BLACK_GUIDE SURVIVORS PRECHECK_LAYERS PRECHECK_BUDGET LATE_WIDTH LATE_K LATE_VIRTUAL'.split():
        env.pop(k,None)
    env.update({k:str(v)for k,v in settings.items()})
    env.update(WHITE_FIRST='1')
    return env

class Worker:
    def __init__(self,end,cap,width=10,exe='build/hold',settings=None,*,compress=True):
        self.compress=bool(compress)
        self.end=end;self.cap=cap;self.width=width;self.exe=exe
        self.settings=dict(TAIL=63,ORDER=5,POLICY=9,DROP=1,CACHE=4,CBITS=15,PERSIST=1,FOLD=5)
        if settings:self.settings.update(settings)
        self.serial=0
    def __enter__(self):
        self.folder=TemporaryDirectory(prefix='white-survival-')
        self.base=Path(self.folder.name)
        self.trace=open(self.base/'history','wb')
        self.reader=open(self.base/'history','rb')
        self.p=subprocess.Popen([str(self.exe),str(self.end),str(self.cap),str(self.width),str(int(self.compress)),str(self.base/'proof')],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.trace,env=runtime(self.settings))
        return self
    def __exit__(self,*exc):
        if exc[0]and self.p.poll()is None:self.p.terminate()
        try:self.p.stdin.close()
        except BrokenPipeError:pass
        rc=self.p.wait()
        self.p.stdout.close();self.trace.close();self.reader.close()
        self.folder.cleanup()
        if not exc[0]:need(rc==0,'solver exit '+str(rc))
    def journal(self):
        p=self.base/('proof-%d.ledger'%self.serial)
        record=p.read_bytes();p.unlink();return record
    def search(self,q,resume=None,seed=None):
        """Returns a CANDIDATE and the bytes. Call Replay.check before acceptance."""
        self.serial+=1
        need(1<=len(q)<self.end and q[0]==112 and len(set(q))==len(q)and min(q)>=0 and max(q)<225,'invalid prefix')
        prefix=self.base/('proof-%d'%self.serial)
        if seed is not None:
            need(self.settings.get('SPILL_EDGES')==1,'need journal mode')
            prefix.with_suffix('.seed').write_bytes(seed)
        self.p.stdin.write((encode(q)+'\n').encode());self.p.stdin.flush()
        line=self.p.stdout.readline().decode().strip()
        extensions=[]
        ceiling=self.cap
        while line.startswith('YIELD '):
            old,k,work,stored=map(int,line.split()[1:])
            need(old==ceiling and work==old and 1<=k<=17 and stored>=0,'bad continuation')
            new=int(resume(old,k,stored)if resume is not None else 0)
            need(not new or old<new<=10**12,'nonincreasing ceiling')
            if new:extensions.append(new);ceiling=new
            self.p.stdin.write(('EXTEND '+str(new)+'\n').encode());self.p.stdin.flush()
            line=self.p.stdout.readline().decode().strip()
        if seed is not None:prefix.with_suffix('.seed').unlink(missing_ok=True)
        trace=self.reader.read().decode()
        if not line:raise ValueError('solver rejected prefix or settings '+encode(q)+' '+trace[-300:])
        a=line.split(',')
        need(len(a)>=33 and int(a[0])==self.serial and int(a[1])==self.end,'search protocol')
        rec=dict(head=encode(q),through=self.end,limit=self.cap,width=self.width,result=a[5],
            obstacle=a[6],reply=a[24],cpu=float(a[15]),wall=float(a[16]))
        for i,name in enumerate(('visits','expanded','explicit_trials','absorbed','immediate','excluded','attempts','body_bytes'),7):
            rec[name]=int(a[i])
        for i,name in enumerate(('hits','negative','reuse_bytes','early','pair','fork','quiet'),17):
            rec[name]=int(a[i])
        for i,name in enumerate(('symmetry','bank','hints','used','deferred','alternate','near','demoted'),25):
            rec[name]=int(a[i])
        if len(a)>33:rec['one']=int(a[33])
        if len(a)>=42:
            for i,name in enumerate(('probe_visits','guides','reads','preferred','stages','won_stage','top_visits','shallow_visits'),34):
                rec[name]=int(a[i])
        if len(a)>=60:
            for i,name in enumerate(('attack_probes','probe_misses','probe_safe','probe_cost'),56):
                rec[name]=int(a[i])
        if len(a)>50:rec['attack_cuts']=int(a[50])
        if len(a)>=56:rec['survivor_hits']=int(a[55])
        if len(a)>=55:rec.update(black_hints=int(a[54]))
        if len(a)>=54:
            rec.update(route_queries=int(a[51]),route_rejected=int(a[52]),route_steps=int(a[53]))
        if len(a)>=50:
            for i,name in enumerate(('edge_hits','old_edges','old_bytes','old_work','journal','loaded','pauses','last_limit'),42):
                rec[name]=int(a[i])
            if extensions:
                need(len(extensions)==rec['pauses'] and ceiling==rec['last_limit'],'continuation')
                rec.update(limit=ceiling,extensions=extensions)
        rec['delays']=[s[6:]for s in trace.splitlines()if s.startswith('DEFER ')]
        pivot=[z.split()[1:]for z in trace.splitlines()if z.startswith('PIVOT ')]
        if pivot:rec['pivots']=[[cell(int(w)),why,(cell(int(b))if int(b)>=0 else '-'),int(cost)]for w,why,b,cost in pivot]
        data=None
        if rec['result']in ('SAFE','SPLIT'):
            path=self.base/('proof-%d.bin'%self.serial)
            data=path.read_bytes();path.unlink()
            rec['sha256']=digest(data)
            if rec['result']=='SAFE':rec['result']='CANDIDATE'
        else:need(rec['result']in ('LIMIT','UNKNOWN'),'invalid status')
        return rec,data
def accept(rec,d,check,q,out=None):
    if d is None:return rec
    t=time.monotonic()
    rec.update(check.check(d,q,rec['through']))
    tag,end,path,_=header(d)
    if len(q)%2:need(rec['reply']==cell(path[-1]),'first reply mismatch')
    rec['replay_seconds']=round(time.monotonic()-t,7)
    rec['result']='WHITE_WIN'if tag==b'H35w'else 'SAFE'
    if out is not None:
        p=Path(out)/(rec['sha256']+'.bin.gz')
        if not p.exists():atomic(p,gzip.compress(d,compresslevel=2,mtime=0))
        else:need(gzip.decompress(p.read_bytes())==d,'wrong local archive')
        rec['certificate']=str(p)
    return rec

def accept_blocks(rec,q,n,chunks,checker,out):
    """Feed a joined witness one block at a time. Never rename a partially
    verified stream. Cross-check mode deliberately materializes small tests."""
    prefix=raw(rec['through'],q,b'')
    if checker.cross:
        d=prefix+b''.join(chunks)
        need(len(d)==n+len(prefix),'length mismatch')
        rec.update(sha256=digest(d),body_bytes=n)
        return accept(rec,d,checker,q,out)
    start=time.monotonic()
    h=hashlib.sha256()
    f=z=p=None
    if out is not None:
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        f=NamedTemporaryFile(dir=out,delete=False)
        p=Path(f.name)
        z=gzip.GzipFile(filename='',mode='wb',fileobj=f,compresslevel=2,mtime=0)
    def feed():
        from itertools import chain
        for v in chain((prefix,),chunks):
            if z:z.write(v)
            h.update(v);yield v
    try:
        counts=checker.frames(len(prefix)+n,feed(),prefix.rstrip())
        rec.update(zip(('verified_nodes','explicit','grouped','white','fouls'),counts))
        rec.update(sha256=h.hexdigest(),body_bytes=n)
        elapsed=round(time.monotonic()-start,7)
        # This includes gzip, hashing and any reads from temporary storage.
        rec.update(replay_seconds=elapsed,streamed=True)
        if z:
            z.close();f.flush();os.fsync(f.fileno());f.close()
            dst=out/(h.hexdigest()+'.bin.gz')
            if dst.exists():
                other=hashlib.sha256()
                with gzip.open(dst)as saved:
                    for data in iter(lambda:saved.read(65536),b''):other.update(data)
                need(other.digest()==h.digest(),'wrong stored stream')
            else:p.replace(dst)
            rec['certificate']=str(dst)
        rec['result']='SAFE'
        return rec
    finally:
        if z:z.close()
        if f:f.close()
        if p:p.unlink(missing_ok=True)
