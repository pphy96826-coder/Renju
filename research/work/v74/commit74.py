"""Atomic publication for v74. Call install() after loading the planner.
pending() includes running jobs only. signed_keys() trusts the published status, never a glob.
finish(f,qs) drains the pool and checks coverage from the frozen v67 obligations.
"""
import contextlib,fcntl,hashlib,json,multiprocessing as mp,os,sys,uuid
from pathlib import Path
import drive74 as d
import collect74 as c
import issue74 as issue

# State is attached to the pre-existing service. In-flight handles survive importlib.reload().
state=vars(issue).setdefault('_commit74_state',dict(jobs={},failed={},installed=False))
def require(ok,reason):
    if not ok:raise ValueError(reason)
def log(*values):print(*values,flush=True)
def root():return c.D74
def sha(raw):return hashlib.sha256(raw).hexdigest()
def token(obj):
    return sha(json.dumps(json.loads(json.dumps(obj)),sort_keys=True,separators=(',',':')).encode())
def read(p):return c.read(p)
def write(p,obj):c.atomic(p,obj)

class Incomplete(RuntimeError):
    def __init__(self,paths,why='unresolved signed frontier'):
        self.paths=tuple(paths)
        super().__init__(why+' '+str(len(paths))+' '+repr([x.hex() for x in self.paths[:8]]))

@contextlib.contextmanager
def exclusive():
    with (root()/'commit.lock').open('a') as fd:
        fcntl.flock(fd,fcntl.LOCK_EX)
        yield

def validate(x):
    g=x['graph'];p=bytes(g['path'])
    require(2<=len(p)<=34 and len(p)%2==0 and p[0]==112 and len(set(p))==len(p) and max(p)<225,'bad claim prefix')
    h=c.validate8(g,c.required(c.V,g),bytes.fromhex(c.ident8()),35).hex()
    require(h==x['digest'] and x['nodes']==len(g['nodes']),'new graph')
    return p

def status():
    row=read(root()/'status.json')
    require(row['profile']==c.ident8() and row['base']==c.HASH67,'different commit profile')
    return row

def index(row):
    by={}
    for h,digest in row['claims'].items():
        p=bytes.fromhex(h);k=d.rt(p)
        require(h==p.hex() and k not in by,'duplicate signed board')
        by[k]=(h,digest)
    return by

def signed_keys():
    return set(index(status()))

def sync_locked(full=False):
    # The status is the commit point. Recover unjournalled files only on upgrading
    # an old writer. Never bless a changed or missing file already in a signed status.
    folder=root()/'claims';files={p.stem:p for p in folder.glob('*.json')}
    old=status() if (root()/'status.json').is_file() else None
    known=old['claims'] if old else {}
    require(set(known)<=files.keys(),'lost signed file')
    for h,f in files.items():
        if h in known and not full:continue
        x=read(f)
        require(validate(x).hex()==h and known.get(h,x['digest'])==x['digest'],'changed signed graph '+h)
    ranks=root()/'ranks.json'
    if full or old is None or set(known)!=files.keys() or not ranks.is_file() or sha(ranks.read_bytes())!=old['sha']:
        c.ranks74()
    row=status()
    require(set(row['claims'])==files.keys() and sha(ranks.read_bytes())==row['sha'],'incomplete rank manifest')
    return index(row)

def recover_locked():
    # A child can die after any file rename. If status did not acknowledge the
    # batch, quarantine only this transaction's own writes and restore old ranks.
    file=root()/'commit74.pending.json'
    if not file.exists():return
    journal=read(file)
    signed=status()['claims'] if (root()/'status.json').exists() else {}
    committed=all(signed.get(h)==digest for h,digest,_,_ in journal['new'])
    if committed:
        for h,digest,claim_hash,marker_hash in journal['new']:
            require(h==bytes.fromhex(h).hex(),'invalid journal path')
            for folder,stamp in [('claims',claim_hash),('markers',marker_hash)]:
                if stamp is not None:
                    require(token(read(root()/folder/(h+'.json')))==stamp,'changed committed file '+h)
    else:
        saved=root()/'commit74-recovery'/journal['id']
        for h,digest,claim_hash,marker_hash in journal['new']:
            require(h==bytes.fromhex(h).hex() and h not in signed,'partial status or invalid path')
            for sub,hash_ in [('claims',claim_hash),('markers',marker_hash)]:
                src=root()/sub/(h+'.json')
                if hash_ is None or not src.exists():continue
                require(token(read(src))==hash_,'foreign file in failed batch '+h)
                dst=saved/sub/src.name
                dst.parent.mkdir(exist_ok=True,parents=True)
                require(not dst.exists(),'recovery collision')
                os.replace(src,dst)
        c.ranks74()
    log('COMMIT_RECOVERY',journal['id'],'accepted'if committed else 'quarantined')
    file.unlink()

def publish(ready):
    checked=[(validate(x),x,marks) for x,marks in ready]
    with exclusive():
        recover_locked()
        current=sync_locked()
        staged=[]
        for p,x,marks in checked:
            h=p.hex();k=d.rt(p)
            if k in current:
                before,digest=current[k]
                if digest!=x['digest']:log('CONFLICT_RETAINED',before,digest,'ignored',h,x['digest'])
                else:log('DUPLICATE_RETAINED',before,digest)
                continue
            require(not (root()/'markers'/(h+'.json')).exists(),'orphan marker '+h)
            current[k]=(h,x['digest']);staged.append((h,x,marks))
        if not staged:return 0
        (root()/'markers').mkdir(exist_ok=True)
        journal=root()/'commit74.pending.json'
        new=[[h,x['digest'],token(x),None if m is None else token(m)]for h,x,m in staged]
        write(journal,dict(id=uuid.uuid4().hex,new=new))
        try:
            for h,x,marks in staged:
                write(root()/'claims'/(h+'.json'),x)
                if marks is not None:write(root()/'markers'/(h+'.json'),marks)
            c.ranks74()
            signed=status()
            require(index(signed)==current and signed['sha']==sha((root()/'ranks.json').read_bytes()),'incomplete publication')
            journal.unlink()
        except BaseException:
            recover_locked()
            raise
        for h,x,marks in staged:log('CLOSED',h,x['digest'],x['nodes'],len(marks or []))
        return len(staged)

def record(x):
    return bool(publish([(x,None)]))

def check_pair(item,pair):
    p,t=item;x,marks=pair
    require(bytes(x['graph']['path'])==p,'verified different root')
    require(isinstance(marks,list),'invalid marker list')
    nodes=x['graph']['nodes']
    for m in marks:
        q=bytes.fromhex(m['reached']);tok=m['token'];j=0
        require(q.startswith(p) and len(q)%2==0 and d.rt(bytes.fromhex(tok['p']))==d.rt(q),'wrong marker board')
        for offset in range(len(p),len(q),2):
            row=nodes[j]
            require(row['black']==q[offset],'marker path diverges')
            j=row['white'][str(q[offset+1])]
        row=nodes[j]
        require((row['black'] if 'black' in row else row['vcf'][0])==tok['b'],'wrong marker first move')
    return x,marks

def collected(f,items,serial=False):
    if not serial:
        try:
            from project74 import batchsign
            pairs=batchsign(items,n=9)
            require(len(pairs)==len(items),'missing projection')
            ready=[check_pair(item,pair)for item,pair in zip(items,pairs)]
        except Exception as exc:
            log('SERIAL_RECHECK',type(exc).__name__,str(exc)[:180])
            serial=True
    failed=[]
    if serial:
        ready=[]
        for item in items:
            try:ready.append(check_pair(item,d.signed(item)))
            except Exception as exc:
                failed.append(item[0].hex())
                log('REPLAY_FAILED',failed[-1],type(exc).__name__,str(exc)[:180])
    if ready:publish(ready)
    if failed:raise RuntimeError('failed serial checks '+repr(failed[:8]))

def launch(items,serial):
    keys=[d.rt(p)for p,t in items]
    proc=mp.get_context('fork').Process(target=collected,args=(None,items,serial))
    proc.start()
    issue.streams.append((proc,keys))
    state['jobs'][proc]=(items,serial)
    log('VERIFY_RETRY'if serial else 'VERIFYING',proc.pid,len(keys),'active',len(issue.streams))

def pending(block=False,*,strict=True):
    while True:
        for proc,keys in issue.streams[:]:
            proc.join(None if block else 0)
            if proc.exitcode is None:continue
            issue.streams.remove((proc,keys))
            items,serial=state['jobs'].pop(proc,([],True))
            if proc.exitcode or not set(keys)<=signed_keys():
                # Never rebuild status outside the same exclusive writer lock.
                with exclusive():
                    recover_locked()
                    published=set(sync_locked())
                failed=set(keys)-published
                log('VERIFY_FAILED',proc.exitcode,'uncommitted',len(failed))
                if failed and items and not serial:
                    launch([(p,t)for p,t in items if d.rt(p)in failed],True)
                    continue
                originals={d.rt(p):p for p,t in items}
                for k in failed:state['failed'][k]=originals.get(k)
        if not block or not issue.streams:break
    if state['failed']:
        for k in signed_keys():state['failed'].pop(k,None)
        if block and strict and state['failed']:
            raise Incomplete([p for p in state['failed'].values() if p is not None],'failed verification, replan required')
    return {k for _,keys in issue.streams for k in keys}

def dispatch(f,items):
    if not items:return
    scheduled=pending()
    while len(issue.streams)>=4:
        issue.streams[0][0].join()
        scheduled=pending()
    skip=scheduled|signed_keys();fresh=[]
    for p,t in items:
        k=d.rt(p)
        if k in skip:continue
        skip.add(k);fresh.append((p,t))
    if fresh:launch(fresh,False)

def remaining(f,qs):
    # Only signed roots can discharge a v67 obligation, directly or through a
    # replacement ancestor. A missing edge in the original frontier is never ignored.
    edges=read(d.DEST/'edges.json')
    require(edges['profile']==d.ident8(),'changed v67 profile')
    roster=read(d.DEST/'frontier.json')['paths']
    original={d.rt(bytes.fromhex(h)):bytes.fromhex(h)for h in roster}
    require(len(original)==len(roster)>0 and {d.rt(p)for p in qs}<=original.keys(),'changed v67 frontier')
    parents={d.rt(bytes.fromhex(x['path'])):x for x in edges['open']}
    require(len(parents)==len(edges['open']) and not set(parents).intersection(original),'overlapping v67 obligations')
    def walk(signed):
        seen=set();todo={}
        def visit(p):
            k=d.rt(p)
            if k in signed or k in seen:return
            seen.add(k)
            if k in original:todo[k]=original[k];return
            require(k in parents,'unknown v67 obligation '+p.hex())
            row=parents[k]
            require(row['need'] and len(row['order'])==len(set(row['order']))==8 and
                    len(set(row['need']))==len(row['need']) and set(row['need'])<=set(row['order']),'bad v67 parent')
            for w in row['need']:visit(p+bytes([row['b'],w]))
        for row in edges['open']:
            if len(row['path'])==4:visit(bytes.fromhex(row['path']))
        return todo,seen
    baseline,seen=walk(set())
    require(baseline==original and set(parents)<=seen,'incomplete v67 obligation graph')
    todo,_=walk(signed_keys())
    return tuple(sorted(todo.values()))

def finish(f,qs):
    pending(True,strict=False)
    with exclusive():
        recover_locked()
        sync_locked(full=True)
        unresolved=remaining(f,qs)
    if unresolved:
        log('UNFINISHED',len(unresolved),[p.hex() for p in unresolved[:8]])
        raise Incomplete(unresolved)
    log('SIGNED_FRONTIER_EMPTY','pending',0,'requires independent release replay')
    return True

def install():
    # Every hot strategy reload may call install(). Drain old processes with their
    # pre-upgrade code once, before changing dispatchers in this coordinator.
    if not state['installed']:
        if issue.streams:pending(True,strict=False)
        with exclusive():
            recover_locked()
            sync_locked()
        state['installed']=True
    issue.pending=pending;issue.send=dispatch
    c.record=record;d.record=record;d.publish74=collected
    for name in ('verifypara74','parallel74'):
        mod=sys.modules.get(name)
        if mod is not None:mod.dispatch=dispatch;mod.collected=collected
