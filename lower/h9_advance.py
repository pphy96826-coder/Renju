"""Finite H8 H9 proof search. Select work from the remaining AND/OR graph,
carry exact journals between passes, and publish only independently replayed roots.
No external messages or jobs are scheduled. A limit is always inconclusive.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,json,time,os,sys,subprocess,gzip,shutil,threading,signal,traceback
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor,as_completed,wait,FIRST_COMPLETED
from functools import lru_cache
from defense import Replay,Worker,accept,cell,digest,encode,parsed,header,atomic,need
from queue33 import rows
from forest import Forest
from h9_catalog import Catalog,position
from bank import canonical
from share_moves import key,copy_reply
from join33 import img,rebind
from check import symmetry
from cascade33 import schedule
from pool_stream import read_seed
from harvest import legal
from h9_bridge import valid

P=Path
T=33
def fixed_h9(q):
    return len(q)>=5 and q[:2]==(112,97) and legal(q)
def write_file(file,heads):
    need(heads and len(set(heads))==len(heads)and all(fixed_h9(q) for q in heads),'invalid fixed H9 queue')
    need(not file.exists(),'existing input '+str(file))
    atomic(file,(''.join(encode(q)+'\n'for q in heads)).encode())
def save(file,item):atomic(file,(json.dumps(item,ensure_ascii=False,separators=(',',':'))+'\n').encode())
def log(message,*args):print(message,*args,file=sys.stderr,flush=True)
def readheads(p):return [parsed(s)for s in p.read_text().splitlines()if s.strip()]
def load(p):return json.loads(p.read_bytes())
@lru_cache(800000)
def kid(q):return position(q)
def orderhint(q,options,prior):
    seen={}
    if q in prior:
        for w in prior[q]:
            if w not in q and legal(q+(w,)):seen[w]=1
    if kid(q)in options:
        h,choices=options[kid(q)]
        tr=rebind(h,q)
        for p in choices:
            w=symmetry(p,tr)
            if w not in q and legal(q+(w,)):seen[w]=1
    return list(seen)
def folder_read(d,dirs):
    for k in dirs:
        if (d/k/'summary.json').is_file():yield d/k
def counts(path):
    return len((path/'trials.jsonl').read_text().splitlines())if (path/'trials.jsonl').exists()else 0
def budget(q,number):
    # Extra time for the last few plies on the shortest unresolved branch.
    b=61 if len(q)<9 else 46 if len(q)<13 else 28 if len(q)<17 else 17
    return int(1e6*min(920,b*1.72**min(7,number)))
def resident(d,tag,paths,heads,jobs,advice,exe,cap,width,keep,space):
    out=(d if d.parts[0]!='cut33' else P('.'))/tag;inp=d/(tag+'.txt');write_file(inp,heads);out.mkdir()
    jobs=min(jobs,len(heads))
    flags=dict(POLICY=9,CACHE=4,CBITS=16,PERSIST=1,TAIL=63,FOLD=5,SLICE=cap//11,SLICE_K=7,SPILL_EDGES=1,EDGE_DEPTH=4)
    if advice:flags['ADVICE']=str(advice)
    args=dict(through=33,positions=len(heads),input_sha=digest(inp.read_bytes()),cap=cap,width=width,jobs=jobs,
               checkers=min(3,jobs),exe=digest(P(exe).read_bytes()),replay=digest(P('build/replay').read_bytes()))
    save(out/'settings.json',args);t0=time.monotonic()
    stats=Counter();tls=threading.local();lock=threading.Lock()
    with ExitStack()as stack,(out/'trials.jsonl').open('x',buffering=1)as fp:
        def one(i,q):
            if not hasattr(tls,'eng'):
                with lock:tls.eng=stack.enter_context(Worker(33,cap,width,exe,flags))
            token=digest(bytes([33])+bytes(q))+'.gz'
            seed=read_seed(paths,token)
            r,body=tls.eng.search(q,seed=seed)
            r.update(id=i,resumed_bytes=len(seed or b''))
            if body is None:
                ledger=tls.eng.journal()
                if keep and len(ledger)>12 and shutil.disk_usage('.').free>space:
                    atomic(out/'ledger'/token,gzip.compress(ledger,compresslevel=1,mtime=0))
                    r['saved_bytes']=len(ledger)
            return q,r,body
        def check(data):
            q,r,body=data
            if not hasattr(tls,'v'):
                with lock:tls.v=stack.enter_context(Replay())
            return accept(r,body,tls.v,q,out/'proofs')
        with ThreadPoolExecutor(jobs)as search,ThreadPoolExecutor(min(3,jobs))as judges:
            todo=iter(enumerate(heads,1));active=set();testing=set();finished=False
            while not finished or active or testing:
                while not finished and len(active)<jobs and len(testing)<5:
                    nxt=next(todo,None)
                    if nxt is None:finished=True;break
                    active.add(search.submit(one,*nxt))
                if not active and not testing:break
                for f in wait(active|testing,return_when=FIRST_COMPLETED).done:
                    if f in testing:
                        testing.remove(f);r=f.result()
                    else:
                        active.remove(f);ans=f.result()
                        if ans[2]is not None:
                            testing.add(judges.submit(check,ans));continue
                        r=ans[1]
                    r.update(elapsed=round(time.monotonic()-t0,5),returned=time.time())
                    stats[r['result']]+=1;stats['visits']+=r['visits']
                    stats['resumed']+=int(bool(r['resumed_bytes']))
                    stats['verified']+=r.get('verified_nodes',0)
                    print(json.dumps(r,separators=(',',':')),file=fp)
    need(counts(out)==len(heads),'missing result')
    save(out/'summary.json',dict(args,wall=round(time.monotonic()-t0,4),counts=stats))
    log('search',tag,len(heads),dict(stats))
class GuidedForest(Forest):
    """An unsuccessful White search can change cost, never establish a loss."""
    k=staticmethod(position)
    WARNING=10**12
    def witness(self,plan,q,judge,dest,log,root_replay=False):
        if root_replay and not judge.cross and hasattr(self,'after_check'):
            from h9_spool import replay_plan
            return replay_plan(self,plan,q,judge,dest,log)
        return super().witness(plan,q,judge,dest,log,root_replay)
    def offer_cost(self,h,children,pieces,unique):
        # A stalled grandchild is not a refutation of its ancestor. At W6
        # charge for the actual unresolved B7 replies and the work below
        # them. A speculative W6 with no existing proof pays for reopening
        # all B7. One dead-end W8 is repaired locally by the normal policy.
        if len(h)==8 and unique and getattr(self,'risks',None):
            from h9_focus import white_eight
            return white_eight(self,h,children,pieces,unique)
        if len(h)==6 and unique and getattr(self,'risks',None):
            odd,even=self.risks
            live=[(x,p) for x,p in zip(children,pieces) if p.price]
            stalled=sum(self.stuck(x) for x in unique.values())
            base=sum(Forest.cost(self,x)for x in unique.values())
            base+=len(live)*180+min(10,stalled)*320
            deep=sum(p.price>=self.WARNING for _,p in live)
            # Give viable W8 replies priority over a small plan where every
            # W8 on one B7 has a direct attack warning. Still try the latter
            # when necessary, and never discard a complete replayable plan.
            base+=min(8,deep)*12500
            if canonical(h,0) in even or canonical(h,0) in getattr(self,'black_hints',()) or any(self.k(x)in odd for x,p in live):
                base+=self.WARNING
            return base
        base=super().offer_cost(h,children,pieces,unique)
        # An engine mate indication is only an ordering signal. In particular
        # a completed subtree always keeps its exact price of zero. An unproved
        # line is still available if other White choices also stall.
        if not base or not getattr(self,'risks',None):return base
        odd,even=self.risks
        # A warning can sit many forced responses below this White decision.
        # Propagate it once. The number of forced plies never multiplies it.
        if canonical(h,0) in even or any(
                p.price and (self.k(x) in odd or p.price>=self.WARNING)
                for x,p in zip(children,pieces)):
            return base+self.WARNING
        return base
    def stuck(self,q):
        runs=self.costs.get(self.k(q),())
        misses=sum(r[0]=='UNKNOWN' for r in runs)
        return misses>=2 or (len(q)>=23 and misses>0) or len(runs)>=6
    def cost(self,q):
        # Keep all legal Black replies. Prefer a route without stalled leaves,
        # including when it requires solving more low cost positions.
        return super().cost(q)+(10000000 if self.stuck(q) else 0)

class Search:
    def __init__(self,a):
        self.a=a;self.d=a.d;self.base=a.out;self.base.mkdir(exist_ok=True)
        self.catalog=Catalog()
        self.local=a.local
        self.code=P('.')if self.local else P('cut33')
        self.root=a.d if self.local else P('.')
        self.started=time.monotonic()
        self.targets=readheads(a.targets)
        scope=fixed_h9 if getattr(a,'all_thirds',False) else valid
        if getattr(a,'archive_plan',None):
            # An archived campaign is isolated from the eight active roots.
            plan=load(a.archive_plan)
            allowed=set(map(parsed,plan['recover']))
            roots=set(map(parsed,plan['roots']))
            need(len(roots)==110 and not a.stream and not a.checked_dir,'invalid recovery mode')
            def scope(q):
                return q in allowed and q[:-1]in roots and fixed_h9(q)and not valid(q)
        need(0<len(self.targets)==len(set(map(kid,self.targets)))and all(len(q)==5 and scope(q)for q in self.targets),'invalid H9 goals')
        digest0=digest(a.targets.read_bytes());manifest=self.base/'input.json'
        if manifest.exists():need(load(manifest)['sha']==digest0,'changed targets')
        else:save(manifest,dict(sha=digest0,targets=list(map(encode,self.targets))))
        self.avoid=defaultdict(set);self.read_roots=set()
        self.options={};self.orders=set();self.budgets={};self.warnings={};self.prior=defaultdict(list);self.published=set()
        self.tx=sys.stdout.buffer if a.stream else None
        self.downloaded=set();self.serial=0
        if a.stream:signal.signal(signal.SIGHUP,signal.SIG_IGN)
        self.existing=load(a.prior)if a.prior else {}
        for s,records in self.existing.items():
            q=parsed(s)
            if q not in self.targets:continue
            for r in records:
                if r.get('kind')in ('SAFE','CANDIDATE') and r.get('through',0)>=25:
                    p=parsed(r['white'])[0]
                    if p not in self.prior[q]:self.prior[q].append(p)
        self.refresh_orders()
        for x in rows(self.base/'confirmed.jsonl'):
            q=parsed(x['head'])
            need(q in self.targets and x['result']=='SAFE' and x['through']==T and x['verified_nodes']>0 and Path(x['certificate']).is_file(),'stale accepted result')
            self.published.add(q)
            if a.resend:self.send(x)
    def send(self,r):
        if self.tx is None:return
        try:
            path=P(r['certificate']);size=path.stat().st_size
            self.tx.write((json.dumps(dict(head=r['head'],reply=r['reply'],sha256=r['sha256'],size=size,verified_nodes=r['verified_nodes']))+'\n').encode())
            with path.open('rb')as f:shutil.copyfileobj(f,self.tx,1024*512)
            self.tx.flush()
        except BrokenPipeError:
            self.tx=None;log('receiver disconnected, continuing locally')
    def record(self,goal,body,judge,fp):
        rec,data=copy_reply(body,goal,33)
        accept(rec,data,judge,goal,self.base/'proofs')
        self._commit(goal,rec,fp)
    def _commit(self,goal,rec,fp):
        need(rec['result']=='SAFE'and rec['verified_nodes']>0 and rec['head']==encode(goal)and
             rec['through']==33 and goal in self.targets and goal not in self.published,'unverified')
        rec['through']=33
        print(json.dumps(rec,separators=(',',':')),file=fp,flush=True)
        os.fsync(fp.fileno());self.published.add(goal);self.send(rec)
        log('verified',rec['head'],rec['reply'],rec['verified_nodes'],len(self.published),'/',len(self.targets))
    def refresh_orders(self):
        for p in sorted(self.d.glob('main*order*/trials.jsonl'))+sorted(self.d.glob('ordH9*/trials.jsonl')):
            if p in self.orders:continue
            for row in rows(p):
                if not row.get('options') or row.get('head','')[:6]!='H8 H9 ':continue
                h=parsed(row['head'])
                if len(h)%2==0:continue
                k=kid(h);weight=int(row.get('budget')or 0)
                if weight<self.budgets.get(k,0):continue
                self.budgets[k]=weight
                moves=tuple(parsed(z['move'])[0]for z in row['options'])
                self.options[k]=(h,moves)
                signals=[]
                for w,z in zip(moves,row['options']):
                    score=str(z.get('eval',''))
                    if score.startswith('-M')and score[2:].isdigit() and 0<int(score[2:])<=T-len(h):
                        signals.append(canonical(h+(w,),0))
                if signals:self.warnings[k]=(len(signals)==len(moves),signals)
                else:self.warnings.pop(k,None)
            if (p.parent/'hints.txt').exists():self.orders.add(p)
    def risks(self):
        return ({k for k,(all_bad,_)in self.warnings.items()if all_bad},
                {z for _,signals in self.warnings.values()for z in signals})
    def inputs(self):
        roots=[];history=[];busy=set();occupied=0
        d=self.d
        paths=set(P('.').glob('m[0-9]*h9*'))|set(P('.').glob('main[0-9]*c*'))|set(P('.').glob('mainH9*'))|set(P('.').glob('mainPlan*'))|set(self.base.glob('join*'))
        if self.local:
            paths=set(d.glob('m[0-9]*h9auto*'))|set(d.glob('mainH9Auto*'))|set(self.base.glob('join*'))
        paths|=set(self.a.include)
        for p in sorted(paths):
            if not p.is_dir():continue
            if not(p/'summary.json').is_file():
                cfg=p/'settings.json';f=d/(p.name+'.txt')
                if not cfg.exists() or not f.exists() or p.name.startswith('mainH9Auto')or 'h9auto'in p.name:continue
                if time.time()-max((z.stat().st_mtime for z in p.glob('*.jsonl')),default=cfg.stat().st_mtime)>1800:continue
                cc=load(cfg)
                if cc.get('through')!=33:continue
                occupied+=cc.get('jobs',0)
                for h in readheads(f):busy.add(kid(h if len(h)%2 else h[:-1]))
                continue
            if (p/'roots.jsonl').exists():
                roots.append(p)
                if p not in self.read_roots:
                    # A split may fail before producing a partial tree (e.g.
                    # an immediate black five). Do not queue that same probe.
                    # This is a scheduling hint, not proof of a loss.
                    for rr in rows(p/'roots.jsonl'):
                        if rr.get('through')!=T or rr.get('partial') or rr.get('result')=='SAFE':continue
                        h=parsed(rr['head'])
                        if len(h)>=6 and not len(h)%2:self.avoid[kid(h[:-1])].add(canonical(h,0))
                    self.read_roots.add(p)
            if (p/'trials.jsonl').exists():history.append(p)
        return roots,history,busy,max(1,self.a.jobs-occupied)
    def suggestions(self,q):
        opts=orderhint(q,self.options,self.prior)
        signal=self.warnings.get(kid(q))
        if signal:
            opts.sort(key=lambda w:canonical(q+(w,),0) in signal[1])
        return opts
    def refinable(self,q):
        # A short, four-candidate ranking cannot establish a dead end.
        return 5<=len(q)<=19 and self.budgets.get(kid(q),0)<4200000
    def prepare(self,g,busy,goals):
        visited=set();work=[];skip=set()
        for p in self.a.omit:
            for line in rows(p):
                if line.get('result')=='SAFE'and line.get('through')==33 and line.get('verified_nodes',0)>0:
                    x=parsed(line['head']);skip.add(kid(x if len(x)%2 else x[:-1]))
        # Only choose new moves for White. Every planned Black move is either
        # backed by a witness or retained as a separate obligation.
        # Claim shared work for its closest-to-completion owner. Assignment
        # by input order strands small branches behind a much larger sibling.
        use=defaultdict(list)
        for q in goals:
            leaves=g.choose(q).leaves
            for h in leaves:use[kid(h)].append(len(leaves))
        ordered=sorted(goals,key=lambda q:(len(g.choose(q).leaves),g.choose(q).price,q))
        for root in ordered:
            plan=g.choose(root)
            if plan.price==0 or kid(root)in skip or kid(root)in busy:continue
            priority=0 if cell(root[2])!='I9'else 1
            def consider(q,p,depth=0):
                k=kid(q)
                if k in visited or k in busy or not p.price:return
                visited.add(k)
                runs=g.costs.get(k,());completed=len(runs)
                offers=g.plans.get(k,[])
                already={canonical(h,0)for h,_,_ in offers}|self.avoid.get(k,set())
                def add(kind,penalty):
                    weight=(penalty,priority,min(len(plan.leaves),450),completed,-len(q),q)
                    work.append((weight,kind,q,root,already))
                if p.kind=='join':
                    # A late White failure can sit below many forced plies.
                    # Revisit the closest ancestor with an untested reply.
                    if p.price>=10000000 and len(q)<=21:
                        options=[w for w in self.suggestions(q)if canonical(q+(w,),0) not in g.dead]
                        if any(canonical(q+(w,),0) not in already for w in options) or k not in self.options or self.refinable(q):
                            add('rescue',-2 if p.price>=g.WARNING and len(q)<=13 else -1 if len(p.leaves)<=12 else 2)
                    elif len(q)<=21 and (len(p.leaves)>=16 or (len(p.leaves)>=5 and len(offers)<2)):
                        # Let an alternate White reply compete against a large subtree.
                        if len(already)<(4 if len(q)<=9 else 2):add('alternate',1 if len(p.leaves)>35 else 3)
                    for h,part in zip(p.source[2],p.parts):
                        if part.price:consider(h,part,depth+1)
                    return
                if p.kind!='split':return
                if g.stuck(q):
                    if len(q)<=21 and (k not in self.options or self.refinable(q) or any(canonical(q+(w,),0) not in already for w in self.suggestions(q))):
                        add('rescue',0)
                    elif not depth or not any(r[0]=='UNKNOWN' for r in runs):
                        if completed<9:add('direct',5)
                    elif len(plan.leaves)<=3 and completed<4:
                        add('direct',5)
                    return
                if len(q)<=21 and (completed or (len(q)==5 and self.suggestions(q))):
                    add('split',0 if completed<=1 else 2)
                else:add('direct',0 if completed<=1 else min(5,completed))
            consider(root,plan)
        grouped=defaultdict(list)
        for item in sorted(work):
            grouped[item[3]].append(item)
        shortlist=[]
        for root,items in grouped.items():
            for i,(weight,kind,q,owner,done)in enumerate(items):
                # Favour the last missing child, then distribute spare slots.
                penalty,*base=weight
                owners=use.get(kid(q),())
                nearest=min(owners,default=len(g.choose(owner).leaves))
                close=sum(n<=3 for n in owners)
                benefit=(64 if nearest==1 else 48 if nearest<=3 else
                         22 if nearest<=10 else 9 if nearest<=32 else 0)
                benefit+=min(21,7*max(0,len(owners)-1))+min(9,3*close)
                rank=penalty*7+min(i,200)//3+int(base[0])*2+min(base[1],120)//15-benefit
                shortlist.append(((rank,-len(owners),*base),kind,q,owner,done))
        return sorted(shortlist,key=lambda x:x[0])
    def propose(self,stamp,tasks,jobs):
        if getattr(self.a,'rank_optional',False) and not self.a.rapfi.is_file():
            return
        unknown=[q for _,kind,q,_,done in tasks if kid(q)not in self.options and len(q)<=23]
        refine=[]
        for _,kind,q,_,done in tasks:
            if kind!='rescue' or kid(q)not in self.options or not self.refinable(q):continue
            if not any(canonical(q+(w,),0)not in done for w in self.suggestions(q)):
                refine.append(q)
                if len(refine)>=max(1,min(10,jobs//2)):break
        for group,label,wide in ((unknown,stamp,False),(refine,stamp+'X',True)):
            if group:self.request_order(label,list(dict.fromkeys(group)),jobs,wide)
        if unknown or refine:self.refresh_orders()
    def request_order(self,stamp,unknown,jobs,wide):
        file=self.d/('ordH9'+stamp+'.txt');out=self.d/('ordH9'+stamp)
        write_file(file,unknown)
        command=[sys.executable,'-B',str(self.code/'rapfi_order.py'),str(self.a.rapfi.resolve()),str(out),str(file),'--game-cap','33','--through','33','--n','9' if wide else '4','--msec','12500' if wide else '3400','--budget','4300000' if wide else '900000','--jobs',str(min(jobs,len(unknown)))]
        with (self.base/('ord'+stamp+'.log')).open('x')as logf:
            status=subprocess.run(command,stdout=logf,stderr=subprocess.STDOUT,timeout=1800)
        if status.returncode:log('ranking unavailable for some leaves',stamp)
    def verify_ready(self,g,goals,stamp):
        dest=self.base/('join'+stamp);dest.mkdir()
        with Replay()as judge,(dest/'trials.jsonl').open('x',buffering=1)as fp,(self.base/'confirmed.jsonl').open('a',buffering=1)as accepted:
            # Write only fully replayed objects. Root acceptance is independent
            # of the scheduler as well as short-horizon and neural move hints.
            # Assembly.finalize has already replayed every byte at this exact
            # prefix. Keep that very file. Mac import still replays it afresh.
            waiting=set(goals)
            def checked_join(rec):
                q=parsed(rec['head'])
                if q not in waiting or q in self.published:return
                src=P(rec['certificate']);target=self.base/'proofs'/src.name
                need(src.parent==dest/'proofs' and src.name==rec['sha256']+'.bin.gz','unexpected checked join')
                target.parent.mkdir(exist_ok=True)
                if not target.exists():
                    try:os.link(src,target)
                    except OSError:
                        from tempfile import NamedTemporaryFile
                        with NamedTemporaryFile(dir=target.parent,delete=False)as tmp:
                            with src.open('rb')as reader:shutil.copyfileobj(reader,tmp)
                            tmp.flush();os.fsync(tmp.fileno())
                        os.replace(tmp.name,target)
                elif not os.path.samefile(src,target):
                    import hashlib
                    with gzip.open(target,'rb')as data:
                        h=hashlib.sha256()
                        for block in iter(lambda:data.read(1<<20),b''):h.update(block)
                        need(h.hexdigest()==rec['sha256'],'invalid existing archive')
                self._commit(q,dict(rec,certificate=str(target)),accepted)
            g.after_check=checked_join
            # Replay complete roots only. The raw fragments are immutable
            # and will all be checked when their root is joined.
            with open(self.base/'joins.log','a')as j:
                import contextlib
                with contextlib.redirect_stdout(j):
                    for q in goals:
                        p=g.choose(q)
                        need(not p.price,'incomplete replay request')
                        if q not in self.published:
                            body=g.witness(p,q,judge,dest,fp,root_replay=True)
                            if q not in self.published:
                                need(body is not None,'missing root bytes')
                                self.record(q,body,judge,accepted)
                        need(q in self.published,'missing verified root')
        save(dest/'summary.json',dict(through=33,counts=g.counts))
    def drain(self,block=False):
        check=getattr(self,'verification',None)
        if check is not None and (block or check.done()):
            check.result()
            self.verification=None
            self.inflight.clear()
    def enqueue(self,g,goals,stamp):
        # Read-only snapshots keep searching while a complete branch replays.
        # No score or incomplete join can create a root certificate. Only one
        # snapshot is queued, bounding resident memory even for large DAGs.
        ready=[q for q in goals if g.choose(q).price==0]
        if not ready:
            dest=self.base/('join'+stamp)
            dest.mkdir()
            save(dest/'summary.json',dict(through=T,counts=dict(g.counts),ready=0))
            return
        self.drain(True)
        self.inflight.update(ready)
        self.verification=self.verifier.submit(self.verify_ready,g,ready,stamp)
    def nearby(self,g,goals,busy,work,limit):
        # Keep a small lane for short, stalled alternatives that the regular
        # search has temporarily replaced by a much larger untested tree.
        from copy import copy
        light=copy(g)
        light.selected={};light.risks=None
        light.cost=Forest.cost.__get__(light)
        seen={kid(q)for _,_,q,_,_ in work[:max(40,self.a.jobs*5)]}|busy
        bonus=[]
        def visit(q,p,root):
            if not p.price or len(bonus)>=limit:return False
            k=kid(q)
            done={canonical(h,0)for h,_,_ in g.plans.get(k,[])}|self.avoid.get(k,set())
            anychild=False
            if p.kind=='join':
                for h,part in zip(p.source[2],p.parts):
                    if part.price:anychild=visit(h,part,root)or anychild
                if anychild:return True
            if k in seen:return k not in busy
            if p.kind=='split' and not g.stuck(q):
                kind='split'if g.costs.get(k)and len(q)<=21 else 'direct'
            elif len(q)<=21 and (k not in self.options or any(
                canonical(q+(w,),0)not in done for w in self.suggestions(q))):
                kind='rescue'
            else:return False
            seen.add(k)
            bonus.append(((-80,),kind,q,root,done))
            return True
        for root in sorted(goals,key=lambda q:len(light.choose(q).leaves)):
            if len(bonus)>=limit:break
            if len(g.choose(root).leaves)<20:continue
            p=light.choose(root)
            if 0<len(p.leaves)<=12:visit(root,p,root)
        # A nearly finished sibling can stay hidden indefinitely behind an
        # even smaller line that keeps producing new failures. Inspect sums
        # for alternate White moves only along the selected Black obligations.
        # Matching proposals never remove any Black child or certify a result.
        shortlist=[];checked=set()
        def alternatives(q,p,root):
            k=kid(q)
            if not p.price or p.kind!='join' or len(q)>17 or k in checked:return
            checked.add(k)
            if len(p.leaves)<=24:
                for h,_,children in g.plans.get(k,()):
                    if h==p.source[0] or canonical(h,0)in g.dead:continue
                    live=[];leaves=set()
                    for x in children:
                        option=g.choose(x)
                        if not option.possible:break
                        if option.price:
                            live.append((x,option))
                            leaves.update(kid(y)for y in option.leaves)
                            if len(leaves)>12:break
                    else:
                        if live and leaves-seen:
                            rank=(len(g.choose(root).leaves)>16,(len(leaves)-1)//6,len(q),len(leaves),h)
                            shortlist.append((rank,root,live))
            for x,option in zip(p.source[2],p.parts):
                if option.price:alternatives(x,option,root)
        for root in goals:alternatives(root,g.choose(root),root)
        for _,root,live in sorted(shortlist,key=lambda v:v[0]):
            if len(bonus)>=limit:break
            for x,option in live:visit(x,option,root)
        picked={kid(q)for _,_,q,_,_ in bonus}
        return bonus+[r for r in work if kid(r[2])not in picked] if bonus else work
    def step(self,index):
        self.drain()
        roots,history,busy,jobs=self.inputs()
        if P('/proc/meminfo').exists():
            mem=int(next(x.split()[1]for x in P('/proc/meminfo').read_text().splitlines()if x.startswith('MemAvailable:')))
            if mem<(5<<20):
                log('memory pressure, postponing new searches',mem)
                time.sleep(24)
                return 'advance'
            # Re-check capacity before every wave. Reserve headroom for
            # verifier, live view, catalogue and temporary proof files.
            jobs=min(jobs,max(1,(mem-(7<<20))//(740<<10)))
            if self.inflight:jobs=min(jobs,18)
        goals=[q for q in self.targets if q not in self.published and q not in self.inflight]
        if not goals:
            self.drain(True)
            need(len(self.published)==len(self.targets),'missing pending goals')
            return 'complete'
        stamp=self.a.label+('%04d'%index);g=GuidedForest(33)
        g.risks=self.risks()
        self.catalog.snapshot(g,roots,history,goals)
        from h9_focus import configure
        configure(g,self)
        view,agenda=schedule(g,goals)
        work=self.prepare(g,busy,goals)
        work=self.nearby(g,goals,busy,work,max(3,jobs//2))
        snapshot=dict(stamp=time.time(),stage=stamp,through=33,ready=len(self.published),
          goals=len(self.targets),available=jobs,actions=len(work),selected_leaves=len(agenda),
          remaining={s:dict(white=r['white'],kind=r['kind'],open=r['open'])for s,r in view.items()})
        try:
            from h9_gap_feed import details
            frontier=details(g,goals,snapshot['remaining'],use_solver=True)
            for goal,item in frontier.items():
                need(item['n']==snapshot['remaining'][goal]['open'],'unmatched frontier')
            snapshot['frontier']=frontier
        except Exception:
            log('detail fallback',stamp);traceback.print_exc(file=sys.stderr)
        save(self.base/'status.json',snapshot)
        log('wave',stamp,'jobs',jobs,'goals',len(goals),'actions',len(work),'leaves',len(agenda),'active exclusions',len(busy))
        if self.a.dry:return 'dry'
        self.enqueue(g,goals,stamp)
        if self.inflight:jobs=min(jobs,18)
        if not work:
            self.drain(True)
            if len(self.published)==len(self.targets):return 'complete'
            return 'busy' if busy else 'exhausted'
        choice=work[:max(40,jobs*5)]
        self.propose(stamp,choice,jobs)
        rescues=Counter();direct=[];splits=[];hints=[];deferred=[];asks=set();splitkeys=set()
        for score,kind,q,owner,done in choice:
            k=kid(q)
            if k in asks:continue
            pref=[w for w in self.suggestions(q) if canonical(q+(w,),0) not in self.avoid.get(k,()) and canonical(q+(w,),0) not in g.dead]
            if pref:hints.append(' '.join(map(str,((33-len(q))//2,1,pref[0],*q))))
            if kind in ('split','alternate','rescue')and len(q)<=21:
                if kind=='rescue' and rescues[owner]>=3:continue
                fresh=[q+(w,)for w in pref if canonical(q+(w,),0)not in done]
                if fresh:
                    # For a late failed defense close to a root, rebuilding
                    # the entire DAG for one White reply at a time dominates.
                    narrow=len(g.choose(owner).leaves)<=12 or score==(-80,)
                    multi=narrow and len(q)>=13 and (kind=='rescue' or
                        any(r[0]=='UNKNOWN'for r in g.costs.get(k,())))
                    quota=3 if multi and len(q)>=17 else 2 if multi else 1
                    for cand in fresh:
                        if quota<=0 or len(splits)>=max(5,jobs*2):break
                        if canonical(cand,0)in splitkeys:continue
                        splits.append(cand);splitkeys.add(canonical(cand,0));asks.add(k)
                        quota-=1
                    if k in asks and kind=='rescue':rescues[owner]+=1
                    continue
                if kind in ('alternate','rescue'):continue
            if len(direct)<max(20,jobs*4):
                direct.append(q);asks.add(k)
        if not direct and not splits:
            # Every selected alternate is exhausted. Enter its actual
            # unresolved children instead of marking the parent complete.
            direct=[q for _,kind,q,_,_ in work if kind not in ('alternate','rescue')][:max(20,jobs*4)]
        if not direct and not splits:
            self.drain(True);return 'needs other White candidates'
        advice=self.d/('tipsH9'+stamp+'.txt')
        if hints:atomic(advice,('\n'.join(hints)+'\n').encode())
        else:advice=None
        if splits:
            name='m'+str(min(map(len,splits)))+'h9auto'+stamp
            inp=self.d/(name+'.txt');write_file(inp,splits)
            level=min(map(len,splits))
            cap=8900000 if level<=8 else 6800000 if level<=12 else 5200000
            cmd=[sys.executable,'-B',str(self.code/'split_live.py'),str(inp),'33',str(self.root/name),'--split',str(len(splits)),
               '--exe',self.a.exe,'--checker','build/replay','--jobs',str(jobs),'--verify',str(min(3,jobs)),'--shared','220','--bits','16',
               '--limit',str(cap),'--plan-limit',str(min(34000000,cap*4)),'--width','38','--slice',str(cap//10),'--save-work','--explicit-fallback',
               '--pause-after','9']
            if advice:cmd.extend(['--advice',str(advice)])
            if getattr(self.a,'archive_plan',None) and level==6 and P('seeds/ledger').is_dir():
                cmd.extend(['--journal-from','seeds'])
            if self.local and shutil.disk_usage('.').free<12*1024**3:cmd.remove('--save-work')
            with (self.base/(name+'.log')).open('x')as f:
                rc=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT).returncode
            need(rc in (0,1)and (self.root/name/'summary.json').is_file(),'split failed '+name)
            log(name,load((self.root/name/'summary.json'))['status'])
        if direct:
            cap=sorted(budget(q,len(g.costs.get(kid(q),())))for q in direct)[len(direct)//2]
            cap=max(cap,min(160000000,max(budget(q,len(g.costs.get(kid(q),())))for q in direct)))
            name='mainH9Auto'+stamp
            resident(self.d,name,roots+history,direct,jobs,advice,self.a.exe,cap,40 if cap<145000000 else 64,(not self.local or shutil.disk_usage('.').free>self.a.reserve+4000000000),self.a.reserve)
        return 'advance'
    def check_groups(self,wait_for_finish=False):
        # Parent verification runs separately from the search. Only the
        # independent replay program can publish a complete third move.
        folder=self.a.checked_dir
        if not folder:return
        # A prior wave may be draining only its last parent checker.
        # Never open a second seal of the same parent in that interval.
        if not self.checker_proc and P('/proc').is_dir():
            def active_parent():
                for p in P('/proc').glob('[0-9]*/cmdline'):
                    try:
                        c=p.read_bytes().split(b'\0')
                        if b'h9_inventory.py'in c and b'--seal'in c and (p.parent/'cwd').resolve()==folder.resolve():return True
                    except OSError:continue
                return False
            while active_parent():
                if not wait_for_finish:return
                time.sleep(12)
        if self.checker_proc:
            if not wait_for_finish and self.checker_proc.poll() is None:return
            if self.checker_proc.wait():
                log('check parent replay log',self.checker_log)
            self.checker_proc=None
        token=(len(self.published),tuple(sorted((f.parent.name,f.stat().st_size)for f in
                   (folder/'build/short33').glob('h9_checked_mac*/trials.jsonl'))))
        if token==self.group_token:return
        self.group_token=token
        label=self.a.label+str(time.time_ns())
        self.checker_log=self.base/('parent'+label+'.log')
        env=dict(os.environ,PYTHONPATH=os.pathsep.join((str(P('cut33').resolve()),str(P.cwd()))))
        with self.checker_log.open('xb')as f:
            self.checker_proc=subprocess.Popen([sys.executable,'-B','-u','h9_inventory.py',
                '--seal','sealed'+label,'--output','whole.json'],cwd=folder,env=env,
                stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
        if wait_for_finish:self.check_groups(True)
    def run(self):
        self.group_token=None;self.checker_proc=None
        self.inflight=set();self.verification=None
        with ThreadPoolExecutor(1)as self.verifier:
            try:self.run_waves()
            finally:self.drain(True)
        if not self.a.dry:self.check_groups(True)
        log('finished',len(self.published),len(self.targets))
    def run_waves(self):
        for i in range(1,self.a.rounds+1):
            space=min(shutil.disk_usage('.').free,shutil.disk_usage(self.a.host_volume).free)
            if space<self.a.reserve:log('storage floor');break
            if time.monotonic()-self.started>=self.a.seconds:break
            if (self.base/('join'+self.a.label+('%04d'%i))).exists():continue
            if not self.a.dry:self.check_groups()
            if (self.base/('stop-'+self.a.label)).exists():
                log('checkpoint requested',self.a.label);break
            result=self.step(i)
            if result!='advance':log('status',result);break
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('targets',type=P);parser.add_argument('out',type=P)
    parser.add_argument('--jobs',type=int,default=31)
    parser.add_argument('--rounds',type=int,default=250);parser.add_argument('--seconds',type=int,default=64800)
    parser.add_argument('--checked-dir',type=P)
    parser.add_argument('--archive-plan',type=P)
    parser.add_argument('--host-volume',type=P,default=P('.'))
    parser.add_argument('--reserve',type=int,default=16*1024**3)
    parser.add_argument('--stream',action='store_true');parser.add_argument('--resend',action='store_true')
    parser.add_argument('--dry',action='store_true');parser.add_argument('--local',action='store_true')
    parser.add_argument('--include',type=P,nargs='*',default=[]);parser.add_argument('--omit',type=P,nargs='*',default=[])
    parser.add_argument('--label',default='v1')
    parser.add_argument('--d',type=P,default=P('cut33/build/short33'))
    parser.add_argument('--prior',type=P)
    parser.add_argument('--exe',default='build/mirror_paired')
    parser.add_argument('--rapfi',type=P,default=P('cut33/rapfi-build/pbrain-rapfi'))
    args=parser.parse_args()
    need(args.jobs>=1 and args.rounds>0 and args.label.isalnum(),'invalid flags')
    if args.local:
        need(args.d.parts[0]!='cut33'and args.exe!='build/mirror_paired','local paths required')
    Search(args).run()
