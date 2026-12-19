"""Emit a read-only view of open H8 H9 lines. Run beside the solver on WSL.
Verified B5 and B3 results, selected plans and task activity have separate sources.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,threading,traceback,sys,time,json,os,re
from pathlib import Path as P
from types import SimpleNamespace
from collections import Counter,defaultdict
from functools import lru_cache
from h9_advance import Search,GuidedForest,rows,parsed,encode,kid,cell,symmetry,need
from join33 import rebind
from queue33 import ident

D=P('cut33/build/short33')
BASE=P('h9campaign')
ALL=P('../h9checked')
def obj(p):return json.loads(p.read_bytes())
def finished():
    out={}
    for r in rows(BASE/'confirmed.jsonl'):
        if r.get('result')!='SAFE' or r.get('through')!=33 or not r.get('verified_nodes'):continue
        q=parsed(r['head'])
        if len(q)==6:q=q[:-1]
        if len(q)!=5 or not (BASE/'proofs'/(r['sha256']+'.bin.gz')).is_file():continue
        out[ident(q)]=r
    return out

def inventory():
    cat=obj(ALL/'whole.json');groups=[];covered=finished()
    for g in cat['groups']:
        if g['verified']or g['third']=='I9' and g['white']!=cat['variant']:continue
        prefix=g['prefix']
        lines=[prefix+' '+b for b in g['pending']if ident(parsed(prefix+' '+b))not in covered]
        groups.append((prefix,lines))
    return groups

@lru_cache(8)
def inverse(t):
    tr=[0]*225
    for x in range(225):tr[symmetry(x,t)]=x
    return tr

def render(q,p,g):
    """Map a transposed proof plan back onto the exact displayed game."""
    need(len(q)%2 and kid(q)==kid(p.h),'position mismatch')
    node={'b':cell(q[-1]),'n':len({kid(z)for z in p.leaves})}
    if p.kind!='join':
        node['attempts']=len(g.costs.get(kid(q),()))
        return node
    h,_,children=p.source
    tr=inverse(rebind(q,h[:-1]));w=tr[h[-1]]
    need(w not in q and len(children)==len(p.parts),'invalid decision')
    node['w']=cell(w)
    todo=[]
    for x,sub in zip(children,p.parts):
        if sub.price:
            b=tr[x[-1]]
            need(b not in q and b!=w,'occupied square')
            todo.append(render(q+(w,b),sub,g))
    need(len(set(v['b']for v in todo))==len(todo),'duplicate black reply')
    node['c']=sorted(todo,key=lambda a:(-a['n'],a['b']))
    return node

def driver_running():
    for file in P('/proc').glob('[0-9]*/cmdline'):
        try:cmd=file.read_bytes().split(b'\0')
        except OSError:continue
        if cmd and cmd[0].endswith(b'python3') and b'cut33/h9_advance.py'in cmd and b'h9campaign'in cmd and b'--dry'not in cmd:
            if b'--label' in cmd:
                tag=cmd[cmd.index(b'--label')+1].decode()
                if (BASE/('stop-'+tag)).exists():continue
            return True
    return False

def selected(g,q,current):
    from forest import Plan
    from bank import canonical
    # Keep the solver's actual W6 for the duration of the wave. A cheaper
    # partial discovered during the wave is not a change in the live line.
    p=g.choose(q)
    if not p.price:return p,None
    alt=[];chosen=[]
    for h,path,children in g.plans.get(kid(q),()):
        if canonical(h,0) in g.dead:continue
        w=cell(inverse(rebind(q,h[:-1]))[h[-1]])
        parts=tuple(g.choose(x)for x in children)
        if not all(z.possible for z in parts):continue
        left=sum(bool(z.price)for z in parts)
        unique={kid(x):x for z in parts for x in z.leaves}
        alt.append((left,len(unique),w))
        if w==current:
            cost=g.offer_cost(h,children,parts,unique)
            chosen.append(Plan(cost,'join',h[:-1],(h,path,children),parts,tuple(unique.values()),moves=1+sum(z.moves for z in parts)))
    if chosen:p=min(chosen,key=lambda z:(z.price,len(z.leaves),z.moves,len(z.parts)))
    best=None
    if alt and p.kind=='join':
        left,n,w=min(alt)
        if left<sum(bool(z.price)for z in p.parts):best=dict(w=w,left=left,n=n)
    return p,best

def snapshot(s,queries,active):
    r,h,_,_=s.inputs();s.refresh_orders()
    g=GuidedForest(33);g.risks=s.risks()
    s.catalog.snapshot(g,r,h,queries)
    from h9_focus import configure
    configure(g,s)
    return details(g,queries,active)

def details(g,queries,active,*,use_solver=False):
    """Serialize one consistent wave. Never choose a different W8 at display time."""
    result={}
    for q in queries:
        p,best=selected(g,q,active.get(encode(q),{}).get('white'))
        if use_solver:p=g.choose(q)
        row=render(q,p,g)
        if best:row['preserved']=best
        row['n']=len({kid(z)for z in p.leaves})
        row['levels']=dict(Counter(len(z) for z in {kid(x):x for x in p.leaves}.values()))
        row['complete']=p.price==0
        row['choices']=len({tuple(a) for a,_,_ in g.plans.get(kid(q),())})
        if not p.price and not row.get('w') and p.kind=='saved':
            r=g.true[kid(q)][3];h=parsed(r['head'])
            if len(h)%2 and r.get('reply')and r['reply']!='-':h+=parsed(r['reply'])
            if len(h)==len(q)+1:row['w']=cell(inverse(rebind(q,h[:-1]))[h[-1]])
        result[encode(q)]=row
    return result

class Watch:
    def __init__(self):
        self.state=(0,{},'');self.stop=threading.Event()
        self.activity={};self.prev={};self.history=defaultdict(list)
        self.last_writes=0
    def build(self):
        s=None
        while not self.stop.is_set():
            try:
                start=time.time()
                qs=[parsed(line)for _,ls in inventory()for line in ls]
                st=obj(BASE/'status.json')
                if 'frontier'in st:
                    self.state=(int(st['stamp']),st['frontier'],st['stage'])
                    if s is not None:
                        s=None
                        import gc
                        gc.collect()
                    self.stop.wait(6)
                    continue
                if qs and s is None:
                    s=Search(SimpleNamespace(d=D,local=False,stream=False,resend=False,out=BASE,
                        targets=D/'fight141.txt',prior=D/'actual141histories.json',include=[D/'recombineMac'],
                        omit=[],jobs=32,archive_plan=None,checked_dir=None))
                if qs:
                    free=int(next(v.split()[1] for v in P('/proc/meminfo').read_text().splitlines()if v.startswith('MemAvailable:')))
                    if free<3400000:
                        self.stop.wait(30);continue
                ready=snapshot(s,qs,st['remaining'])if qs else {}
                self.state=(int(time.time()),ready,st['stage'])
                self.stop.wait(max(12,32-(time.time()-start)))
            except Exception:
                traceback.print_exc(file=sys.stderr);self.stop.wait(24)
    def activity_since(self,now):
        # Only read completed JSON lines, never infer a win from a queue return.
        for f in P('.').glob('*/settings.json'):
            if not re.fullmatch(r'(?:m\d+h9(?:auto|side)\w+|mainH9(?:Auto|Peer|Spare)\w+)',f.parent.name):continue
            if f.stat().st_mtime<now-3000:continue
            for fn in ['jobs.jsonl','trials.jsonl']:
                path=f.parent/fn
                if not path.is_file() or path.stat().st_mtime<now-300:continue
                pos,items=self.activity.setdefault(path,[0,[]])
                if path.stat().st_size<=pos:continue
                with path.open('rb')as src:
                    src.seek(pos)
                    for raw in src:
                        if not raw.endswith(b'\n'):break
                        rec=json.loads(raw);h=rec.get('head','').split()
                        stamp=rec.get('returned')
                        if len(h)>=5 and rec.get('through')==33 and stamp and now-300<=stamp<=now+3:
                            items.append((int(stamp),' '.join(h[:5]),rec.get('result')=='SAFE'and rec.get('verified_nodes',0)>0))
                        pos+=len(raw)
                    self.activity[path][0]=pos
        view=defaultdict(Counter)
        for path,record in list(self.activity.items()):
            fresh=[v for v in record[1]if v[0]>=now-300];record[1]=fresh
            if not fresh and (not path.is_file()or path.stat().st_mtime<now-300):del self.activity[path]
            for ts,h,ok in fresh:
                view[h]['done']+=1;view[h]['safe']+=int(ok);view[h]['last']=max(ts,view[h]['last'])
        return view
    def collect(self):
        now=int(time.time());groups=inventory();active=obj(BASE/'status.json')
        snap,views,round_id=self.state
        if 'frontier'in active:
            snap,views,round_id=int(active['stamp']),active['frontier'],active['stage']
        tasks=self.activity_since(now);rowsout=[];checking=[]
        running=driver_running()
        for parent,lines in groups:
            if not lines:checking.append(parent)
            for seq in lines:
                v=views.get(seq)
                initial=active['remaining'].get(seq)
                state='open'
                if v and v.get('complete'):
                    state='checking' if running and (not initial or initial.get('open')==0) else 'ready'
                if not v:
                    v={'w':initial.get('white')if initial else None,'n':initial.get('open')if initial else None}
                if state in ('checking','ready'):
                    v={'w':v.get('w')or self.prev.get(seq,{}).get('w')or (initial or {}).get('white'),'n':0,'c':[],'levels':{}}
                matching=initial and initial.get('white')==v.get('w')
                item=dict(prefix=seq,state=state,tree=v,activity=tasks[seq],running=bool(running and matching),alive=running,
                          switching=bool(running and initial and not matching))
                if snap and views.get(seq) and self.prev.get(seq,{}).get('stamp')!=snap:
                    prev=self.prev.get(seq)
                    nm={'stamp':snap,'w':v.get('w'),'n':v.get('n'),'left':len(v.get('c',[]))}
                    if prev and any(nm[k]!=prev[k]for k in ['n','w','left']):self.history[seq].append(prev)
                    self.prev[seq]=nm
                    self.history[seq]=self.history[seq][-8:]
                if self.history[seq]:item['before']=self.history[seq][-1]
                rowsout.append(item)
        rowsout.sort(key=lambda x:x['prefix'])
        final=(ALL/'whole33/H9-B33-replayed.json').is_file()
        return dict(version=3,root='H8 H9',through=33,stamp=now,treeStamp=snap,confirmed=final,
              round=round_id,rows=rowsout,checking=checking)
def run(seconds):
    w=Watch();thread=threading.Thread(target=w.build,daemon=True);thread.start();start=time.monotonic()
    try:
        while True:
            try:
                data=w.collect()
                if data['treeStamp'] or not data['rows']:
                    print(json.dumps(data,separators=(',',':')),flush=True)
            except (FileNotFoundError,ValueError,KeyError)as exc:
                print('retrying read',type(exc).__name__,file=sys.stderr,flush=True)
            if time.monotonic()-start>seconds:return
            w.stop.wait(7)
    finally:w.stop.set()
if __name__=='__main__':
    run(int(sys.argv[1]))
