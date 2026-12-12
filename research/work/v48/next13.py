"""v48 continuation. The prior v21 driver checks both full-root receipts before deciding which processes to create."""
from deck48 import *
import next12,shutil
def identity():
    inputs=[*sorted((J/'src').glob('*.py')),SEA/'installed.json',SEA/'after.json',END12/'checkpoint/hashes.json']
    inputs+=[DECK/(h+'.json') for h in active]
    return sha(next12.fingerprint().encode()+b''.join(sha(f.read_bytes()) for f in inputs)).hex()
def branch():
    next12.R12=R13;parent=next12.engine()
    class Resume(parent):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            require(self.tag in active,'unverified root receipt')
            self.held48=set();self.picks48={};self.uses48=0
        def options(self,p,related=True):
            z=super().options(p,related)
            if not related or self.h.get(board(p)):return z
            head=getattr(self,'picks48',{}).get(board(p),[])
            return list(dict.fromkeys(head+list(z))) if head else z
        def phase_search(self,p,depth):
            if board(p) in getattr(self,'held48',()):self.uses48+=1
            return super().phase_search(p,depth)
        def warm7(self):
            z=read(DECK/(self.tag+'.json'))
            require(z['h']==self.tag and z['profile']==self.graph.id.hex(),'profile')
            ranks,added=merge(self.frozen,z['rank'])
            todo={};known={};count=0;used=set()
            for t in z['parents']:
                a=moves(t['after']);p=a[:-1];b=a[-1];k=board(a).hex()
                require(reachable(p,self.r,self.h) and V.in_area(b,p),'bad prefix')
                pinned=self.h.get(board(p))
                require(not pinned or b==pinned[0],'pin')
                replies=check_action(self.r,p,b)
                require(replies and len(ranks[k][:4])==4 and set(ranks[k][:4])<={w for w in replies if V.in_area(w,a)},'parent order')
                used.add(k);self.picks48.setdefault(board(p),[]).append(b)
            for t in z['plans']:
                p=moves(t['path']);obj=t['graph'];ids=required(V,obj);used.update(ids)
                require(p.startswith(self.p) and reachable(p,self.r,self.h) and all(p[i] in ranks[board(p[:i]).hex()][:4] for i in range(3,len(p),2)),'off-policy')
                n=verify(self.cache44,p,obj,4,ranks,self.h,35)
                require(n==t['nodes'] and validate(obj,ids,self.graph.id,35).hex()==t['digest'],'verification')
                count+=n;known[board(p)]=V.from_json(obj)
            require(set(added)<=used and len(known)==len(z['plans']),'unlinked additions')
            for i,x in enumerate(z['todo']):
                q=moves(x['q']);a=q[:-1];order=ranks[board(a).hex()][:4]
                require(q.startswith(self.p) and reachable(q,self.r,self.h) and all(q[j] in ranks[board(q[:j]).hex()][:4] for j in range(3,len(q),2)),'task')
                todo[q]=(-46000+i,dict(prefix=seq(a),order=list(map(co,order)),missing=[co(q[-1])]))
            self.frozen.update(added);self.memo.update(known);self.held48=set(known)
            self.priority44.update(todo)
            if board(self.p) in known:
                self.dfpn_secs=0;self.resume_hole='';self.best=4;self.hole='';self.priority44.clear()
            self.cooldown.difference_update(board(q) for q in todo)
            if board(self.p) in known:
                self.prejoined=[]
            else:super().warm7()
            require(self.held48<=self.memo.keys() and all(self.frozen[k][:4]==v for k,v in z['rank'].items()),'lost seed')
            self.report48=dict(root=seq(self.p),seeds=len(known),nodes=count,added=len(added),pending=len(todo),admitted=sum(q in self.priority44 for q in todo))
            V.report(dict(event='v48-ready',**self.report48))
        def store44(self):
            super().store44()
            if not self.test44:atomic(R13/('use-'+self.tag+'.json'),dict(reused=self.uses48,ready=getattr(self,'report48',{})))
    return Resume
def trial48(h):
    with tempfile.TemporaryDirectory(dir=tdroot) as td:
        folder=Path(td);old=control.install_copy(folder,h)
        s=worker(bytes.fromhex(h),4,245,400)
        s.trace=folder/'trace.json';s.test44=True;s.flush_enabled=False;s.dfpn_secs=6;s.max44=5;s.jobs44=1
        s.graph.close();s.graph=IndexedGraph(4,35,dbcopy)
        try:
            s.before()
            require(s.cache44.raw is s.r and s.snap.parent==V.RUN and s.cache.parent==N.STATE,'private paths')
            seed=read(DECK/(h+'.json'))['plans'][0];p=moves(seed['path'])
            hit=s.phase_search(p,17)
            require(hit and s.uses48>=1 and V.plan_json(p,hit)==seed['graph'],'cache')
            s.dead=time.monotonic()+4
            ans=s.phase_search(s.p,17)
            if ans and p!=s.p:verify(s.r,s.p,V.plan_json(s.p,ans),4,s.frozen,s.h,35)
            s.save(force=True);cur=read(s.snap)
            require(all(cur['ranks'].get(k,[])[:len(v)]==v for k,v in old['ranks'].items()),'lost prefix')
            return h,dict(**s.report48,retained=True,cache_hits=s.uses48,visits=s.visits,seed=seq(p))
        finally:s.exports.clear();s.done()
def smoke48():
    global worker,tdroot,dbcopy
    ready();worker=branch();control.CHECKPOINT=END12/'checkpoint'
    with tempfile.TemporaryDirectory(dir=J) as td:
        tdroot=Path(td);dbcopy=tdroot/'trial.db'
        shutil.copyfile(END12/'graph.sqlite3',dbcopy)
        with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:rows=dict(pool.map(trial48,active,chunksize=1))
    ready();obj=dict(parts=rows,signature=identity(),ok=all(x['cache_hits']>0 and x['retained'] for x in rows.values()))
    atomic(J/'smoke13.json',obj);print('SMOKE',js(obj),flush=True)
if __name__=='__main__':
    if '--smoke' in sys.argv:smoke48()
    elif '--run' in sys.argv:
        ready();sm=read(J/'smoke13.json')
        require(sm['ok'] and sm['signature']==identity(),'smoke signature')
        R13.mkdir(exist_ok=False);next43.configure=branch;next43.run(12)
        atomic(R13/'completed.json',read(Y/'round-13.json'))
    else:ready();print('ready')



