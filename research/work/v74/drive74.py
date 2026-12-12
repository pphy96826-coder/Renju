"""Run a resumable frontier with verified short leaves and first-seen frozen White rankings."""
from rapid74 import *
from collect74 import record,ranks74
import fcntl
from pathlib import Path
import gc
def offer74(book,a,ws,v,miss):
    if not len(ws)==len(set(ws))==8 or not set(miss)<=set(ws):raise ValueError('edge')
    r=book[rt(a[:-1])];b=a[-1]
    if b not in r or (len(miss),v)<(len(r[b]['miss']),r[b]['value']):
        r[b]=dict(a=a.hex(),ws=ws,value=v,miss=miss)
def absorb74(f,book,count,folder):
    pending=[]
    for doc in packrapid(folder):
        count[rt(bytes.fromhex(doc['p']))]+=1
        for h,z in doc['records']:
            p=bytes.fromhex(h);k=rt(p)
            if k in f.trees:continue
            if z[0]=='s':
                require(rt(bytes.fromhex(z[1]['p']))==k and z[1]['mate10']==mate.VERSION,'short prefix')
                f.trees[k]=Short(z[1])
            elif z[0]=='v':f.trees[k]=('v',tuple(z[1]))
            elif z[0]=='t':f.trees[k]=('t',z[1])
            else:
                require(z[0]=='g','unsupported');pending.append((p,z[1],z[2]))
        for h,ws,v,miss in doc['edges']:
            a=bytes.fromhex(h)
            offer74(book,a,ws,v,miss)
            if f.rank.get(rt(a),[])[:8]!=ws:pending.append((a[:-1],a[-1],ws))
    # Read the immutable winners of SQLite INSERT OR IGNORE. Cross-process order must always coincide.
    unseen=[]
    with sqlite3.connect(DB74.as_uri()+'?mode=ro',uri=True) as db:
        for p,b,ws in sorted(pending,key=lambda x:-len(x[0])):
            a=p+bytes([b]);ka=rt(a);k=rt(p)
            if len(f.rank.get(ka,[]))<8:
                row=db.execute('select ord from extra where h=? and a=?',ka).fetchone()
                require(row and list(row[0])[:8]==ws,'uncertified action')
                f.rank[ka]=ws
            require(f.rank[ka][:8]==ws,'stale')
            if k in f.trees:continue
            kids={w:f.trees.get(rt(a+bytes([w]))) for w in ws}
            miss=[w for w in ws if not kids[w]]
            if miss:offer74(book,a,ws,35-len(p),miss)
            else:f.trees[k]=('g',b,tuple(ws),kids)
def loadbase():
    f,qs,acts=warmbase()
    book=defaultdict(dict);counter=Counter()
    for k,choices in acts.items():
        for b,d in choices.items():
            if len(d)<5:continue
            v,num,reps,line,miss=d[:5]
            book[k][b]=dict(value=v,miss=list(miss),ws=None)
    # Use archived edges only when every ranking is still bound at the actual board.
    absorb(f,book,D74/'front')
    for p in qs:counter[rt(p)]+=1
    print('INPUT',len(qs),len(book),len(f.trees),flush=True)
    alt=defaultdict(list)
    opened={x['path']:x for x in read(DEST/'edges.json')['open']}
    pins=V.proof_pins(True)
    for x in read(HOME66/'maximin.json')['rows']:
        p=bytes.fromhex(x['p'])
        if len(p)!=4 or p[:2]==E11 or x['p'] not in opened or board(p) in pins:continue
        for opt in x['options']:
            b=opt['b'];a=p+bytes([b])
            if opt['shadow'] or b==opened[x['p']]['b'] or opt['floor']<x['options'][0]['floor']:continue
            if f.rank.get(rt(a),[])[:8]!=opt['ws']:continue
            alt[p].append((b,opt['ws'],opt['length']))
            for r,w in zip(opt['after'],opt['ws']):
                q=a+bytes([w]);require(rt(q)==rt(bytes.fromhex(r['q'])),'wrong seed')
                seed[rt(q)]=r['value']
    return f,qs,book,counter,alt

class Reach(Solver):
    def expand(self,q):
        k=rt(q)
        if self.u.lookup(q):return {}
        if k in self.cache:return self.cache[k]
        if k in self.src:
            for b,d in list(self.src[k].items()):
                a=q+bytes([b]);ws=self.f.rank.get(rt(a),[])[:8]
                if d['ws'] is None and len(ws)==8 and set(d['miss'])<=set(ws):d['ws']=ws
                if d['ws']!=ws or not ws:del self.src[k][b]
            if not self.src[k]:del self.src[k]
        return super().expand(q)
def compact_init():
    t=time.monotonic()
    cfg=loadbase()
    print('LOADED',round(time.monotonic()-t,3),flush=True)
    return cfg
def signed(item):
    p,t=item
    with local70() as u:
        proof,toks=export(u,p,t)
        c=u.issue(p,proof)
        return c,toks
def publish74(f,roots):
    if not roots:return
    with mp.get_context('fork').Pool(min(8,len(roots))) as pool:
        for c,toks in pool.imap_unordered(signed,roots):
            h=bytes(c['graph']['path']).hex()
            record(c);atomic(D74/'markers'/(h+'.json'),toks)
            print('CLOSED',h,c['digest'],c['nodes'],len(toks),flush=True)
    ranks74()
def plan(f,qs,book,counter,alt,idx):
    signed_h={x.stem for x in (D74/'claims').glob('*.json')}
    needs=[];closed=[];skips=set();fan=Counter();history={}
    with local70() as u:
        s=Reach(f,u,book);s.visits.update(counter)
        def consider(p,v,extra=0):
            ts=[q for k,q in v.items() if k not in f.trees and len(q)<=32 and not tactic.exclude(q)]
            if not ts:return
            fan.update(rt(q) for q in ts)
            history[p.hex()]=[q.hex() for q in ts]
            needs.append((p,ts,extra))
        for p in qs:
            if any(p.hex().startswith(h) for h in signed_h):continue
            todo=s.expand(p)
            if not todo:closed.append((p,u.lookup(p)))
            else:consider(p,todo)
        for p,rows in alt.items():
            if p.hex() in signed_h or any(q.startswith(p) for q,_ in closed):continue
            for b,ws,v in rows:
                a=p+bytes([b]);left={}
                for w in ws:left.update(s.expand(a+bytes([w])))
                if not left:
                    t=graft(u,p,b,ws)
                    if t:closed.append((p,t));skips.add(p);break
                else:consider(a,left,1.4)
        f.trees.update(u.memo)
    print('PLAN',idx,'ready',len(closed),'remaining',len(needs),'candidate leaves',len(fan),'single',sum(len(x[1])==1 for x in needs),flush=True)
    publish74(f,closed)
    def price(q):
        t=counter[rt(q)];n=len(q)
        return (1+2.2*t*t)*(.68 if n>=14 else 1.)/fan[rt(q)]
    jobs={};rows=[]
    for p,ts,extra in sorted(needs,key=lambda x:sum(price(q) for q in x[1])+x[2]):
        if p[:4] in skips:continue
        cand=[q for q in ts if rt(q) not in jobs and rt(q) not in f.trees]
        if not cand:continue
        for q in sorted(cand,key=price):
            if len(jobs)>=54:break
            jobs[rt(q)]=(q,9 if counter[rt(q)]==0 else 15)
        rows.append([p.hex(),len(ts)])
        if len(jobs)>=54:break
    atomic(D74/('q%03d.json'%idx),dict(i=idx,frontier=history,chosen=rows))
    return list(jobs.values())
def loop(limit):
    f,qs,book,counter,alt=compact_init()
    (D74/'markers').mkdir(exist_ok=True)
    for d in [D74/'probe']:
        if (d/'complete.json').exists():absorb74(f,book,counter,d)
    for i in range(limit+1):
        require(live74(),'stopped')
        folder=D74/('wave%03d'%i)
        if (folder/'jobs.json').exists():
            jobs=[(bytes.fromhex(h),s) for h,s in read(folder/'jobs.json')]
        else:
            jobs=plan(f,qs,book,counter,alt,i)
            if not jobs or i==limit:
                print('STOP',i,len(jobs),flush=True);break
        if not (folder/'complete.json').exists():
            gc.collect();rapidbatch(folder,jobs,18)
        absorb74(f,book,counter,folder)
        print('ROUND',i,len(f.trees),len(book),flush=True)
if __name__=='__main__':
    lock=(D74/'schedule.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_NB|fcntl.LOCK_EX)
    loop(int(sys.argv[1]))
