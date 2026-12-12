"""Live candidate policy. Strictly below 50% immediately stops the branch. Keep completed evidence separate."""
from threshold64 import *
from trial64 import Repair
class Backjump(Exception):
    pass
class EarlyBlack(DeepBlack):
    def monitor(self,p,b,d,x,end,depth):
        q=p+bytes([b,d['miss'][0]])
        if len(q)>32 or time.monotonic()>=end:return
        y=self.query_one(q,LIMITS[1])
        if y and y['rate'] is not None and y['rate']<.50:
            self.counts['pairs']+=1
            raise Backjump(q,trigger64(self,q,y['rate']),y)
        if not trigger(x,y):self.counts['pairs']+=1;return
        self.counts['pairs']+=1
        x2=next(iter(self.evaluate(p,AGAIN)),None)
        y2=next(iter(self.evaluate(q,AGAIN)),None)
        self.events.append(dict(p=p.hex(),b=b,w=q[-1],before=x,after=y,pre2=x2,post2=y2,confirmed=trigger(x2,y2)))
        event=trigger64(self,q,y2 and y2['rate'],confirmed_drop=trigger(x2,y2))
        if event:raise Backjump(q,event,y2)
    def tryaction(self,p,b,v):
        d=super().tryaction(p,b,v)
        if d is None:
            row=self.edges.get(p+bytes([b]))
            if row and row['miss']:
                w=defense.refutes(p,b,row['miss'])
                if w==None:
                    z=counter63.cut(p,b,row['ws'],lambda q,m:repair8.forest.rank.get(rt(q+bytes([m])),[])[:8])
                    if z:w=z['w']
                if w!=None:
                    q=p+bytes([b,w])
                    raise Backjump(q,trigger64(self,q,None,refutation=True),None)
        return d
    def solve(self,p,end):
        self.redirect=None
        try:return super().solve(p,end)
        except Backjump as exc:
            q,event,y=exc.args
            self.redirect=dict(path=q.hex(),event=event,score=y)
            self.counts['redirect']+=1
    def task50(self,p,sec,ms):
        doc=super().task50(p,sec,ms)
        doc['redirect']=self.redirect
        return doc
def complete(f):
    src=read(HOME64/'threshold.json')
    todo=read(HOME63/'joint.json')['todo']
    earlier={r['p'] for r in src['rows'] if r['category']=='active'}
    for h,ts in todo.items():
        if h in earlier:continue
        p=bytes.fromhex(h)
        aligned=Counter(tuple(q[len(p):len(p)+2]) for q in map(bytes.fromhex,ts) if len(q)>len(p) and rt(q[:len(p)])==rt(p))
        if aligned:
            b,w=min(aligned,key=lambda a:(-aligned[a],a));kind='same-board'
        else:
            d=next(e for e in read(HOME63/'rerouted.json')['rows'] if e['p']==h)
            b=d['new'];w=f.rank[rt(p+bytes([b]))][0];kind='planned-alternative'
        ws=f.rank[rt(p+bytes([b]))][:8]
        r=judge(('active',p,b,w,ws));r['match']=kind
        src['rows'].append(r)
    require({r['p'] for r in src['rows'] if r['category']=='active'}==set(todo),'missing root')
    atomic(HOME64/'complete.json',src)
    return src['rows']
def dispatch():
    f=load64();rows=complete(f)
    # Test the same exception and dispatcher used in production on real measurements.
    queue={};tests=[]
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=EarlyBlack(td);u.counts=Counter();u.events=[]
        try:
            for r in rows:
                if not r.get('event'):continue
                p=bytes.fromhex(r['p']);b=r['b'];q=p+bytes([b,r['w']])
                if r['after']['rate']<.50:
                    u.scores={rt(q):dict(r['after'])}
                    try:u.monitor(p,b,dict(miss=[r['w']]),r['before'],time.monotonic()+5,0)
                    except Backjump as e:line,event,y=e.args
                    else:raise RuntimeError('missed <50')
                    require(line==q and event['low'],'bad redirect')
                    tests.append(q.hex())
                else:event=r['event']
                if not event.get('p'):continue
                a=bytes.fromhex(event['p']);key=rt(a)
                if key not in queue:queue[key]=dict(p=a.hex(),exclude=[],cases=[])
                group=queue[key]
                group['cases'].append(dict(line=q.hex(),why=r['category'],score=r['after']['rate'],low=event['low']))
                for m in event['exclude']:
                    if m not in group['exclude']:group['exclude'].append(m)
        finally:u.close()
    recorded=read(HOME64/'jumps.json')['rows']
    out=[]
    for g in queue.values():
        prior=next((t for t in recorded if t['p']==g['p'] and set(t['exclude'])>=set(g['exclude'])),None)
        if prior:r=dict(**g,options=prior['options'],cached=True)
        else:r=task(g);r['cached']=False
        require(all(o['move'] not in g['exclude'] for o in r['options']),'excluded move')
        out.append(r)
    atomic(HOME64/'redirect.json',dict(base=HASH63,profile=ident8(),tests=tests,queue=out))
    print('DISPATCH',len(tests),len(out),flush=True)
if __name__=='__main__':dispatch()
