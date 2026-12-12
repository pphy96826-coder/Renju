"""Pool equal 7 s repairs behind identical 1.8 s multipv probes. Trials have private proof memos."""
from bench64 import *
from collections import defaultdict,Counter
class Repair(DeepBlack):
    # Do not recursively change the strategy under evaluation. The outer policy chooses the next cut.
    def monitor(self,*a):return None
    def reset(self):
        self.visited=set();self.calls=0;self.events=[];self.scores={};self.bans={}
        self.edges={};self.counts=Counter();self.failed.clear();self.ms=1200
    def check(self,p,b,until,pv):
        d=self.tryaction(p,b,35-len(p))
        if not d:return None
        a=p+bytes([b])
        if d.get('terminal'):
            t=('t',b);self.memo[rt(p)]=t
            return dict(closed=True,b=b,missing=[],ws=[])
        kids={};hint=None
        for w in d['ws']:
            q=a+bytes([w]);z=self.lookup(q)
            if not z and time.monotonic()<until:
                z=self.visit(q,until,hint,pv[2:] if pv[:2]==[b,w] else [],1)
            if z:
                kids[w]=z
                if z[0]=='g':hint=z
        missing=[w for w in d['ws'] if w not in kids]
        if not missing:self.memo[rt(p)]=('g',b,tuple(d['ws']),kids)
        return dict(closed=not missing,b=b,missing=missing,ws=d['ws'])
def execute(u,task):
    c,ind,t=task
    path=bytes.fromhex(c['line']);p=path[:ind];common=c['common']
    assert t['p']==p.hex() and t['b']==path[ind]
    opts=t['options'];start=time.monotonic();u.reset()
    u.depth=ind;u.deadline=start+7.0
    trials=[];chain=[];local=None;top=None;cert=None
    for option in sorted(opts,key=lambda z:(len(z['miss']),score(z))):
        if time.monotonic()>=u.deadline:break
        b=option['move'];require(b!=path[ind],'did not move')
        d=u.check(p,b,u.deadline,option.get('pv') or [])
        if not d:continue
        require(d['ws']==option['ws'],'rank mismatch')
        trials.append(d)
        if not d['closed']:continue
        local=ind;top=ind
        for j in range(ind-2,common-1,-2):
            q=path[:j];e=u.check(q,path[j],u.deadline,[])
            if not e:break
            chain.append(e)
            if not e['closed']:break
            top=j
        break
    elapsed=time.monotonic()-start
    if local!=None:
        q=path[:top];cert=u.issue(q,u.lookup(q))
        require(bytes(cert['graph']['path'])==q,'wrong scope')
    residual=sum(len(r['off']) for r in c['rows'] if common<=r['i']<(top if top!=None else ind))
    if local==None:residual+=min([len(d['missing']) for d in trials]+[8])
    elif chain and not chain[-1]['closed']:residual+=len(chain[-1]['missing'])-next(len(r['off']) for r in c['rows'] if r['i']==top-2)
    return dict(line=path.hex(),ind=ind,common=common,probes=t['seconds'],elapsed=round(elapsed,4),trials=trials,chain=chain,
        local=local!=None,top=top,complete=top!=None and top<=common,residual=residual,claim=cert)
def trial(task):
    c,i,t=task
    key=sha(bytes.fromhex(c['line'])+bytes([i])).hex()
    target=HOME64/'attempts'/(key+'.json.gz')
    if target.exists():return
    require(live64(),'stopped')
    with tempfile.TemporaryDirectory(dir=HOME64) as td:
        u=Repair(td)
        try:
            d=execute(u,task);tmp=target.with_suffix('.tmp')
            tmp.write_bytes(gzip.compress(js(d).encode(),compresslevel=3,mtime=0));tmp.replace(target)
            print('COMPARE',i+1,int(d['local']),int(d['complete']),d['top'],d['residual'],d['elapsed'],flush=True)
        finally:u.close()
def run():
    f=setup64();groups=read(HOME64/'layout.json')
    pool=read(HOME64/'pool.json')
    index={(t['p'],t['b']):t for t in pool['trials']}
    tasks=[]
    for c in groups:
        path=bytes.fromhex(c['line'])
        for i in sorted(set(sum(c['choices'].values(),[]))):tasks.append((c,i,index[path[:i].hex(),path[i]]))
    print('TASKS',len(tasks),flush=True)
    (HOME64/'attempts').mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(12,maxtasksperchild=6) as proc:
        for _ in proc.imap_unordered(trial,tasks,chunksize=1):pass
    require(len(list((HOME64/'attempts').glob('*.gz')))==len(tasks),'incomplete')
    print('END TRIALS',len(tasks),flush=True)
if __name__=='__main__':run()
