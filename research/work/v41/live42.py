"""Opt-in v42 search, single bounded round with original locks, ranking, proof and gate."""
import argparse,time,fcntl
from catalog import *
import finish,ledger
import source_h8_width_continue_v23 as C
from run_v40 import ready,snapshot

def runner(tag):
    idx=ready()
    require(read(X/'positive.json')['accepted']>=2400,'positive test missing')
    e=read(X/'end42-cold.json')['counts']
    require(e['cases']>=320 and e['v42_won']==e['v40_won'] and e['checked_sole']>=300 and e['omission']>0,'end test')
    library=load(tag)
    metas={h:read(X/(tag+'-'+h+'.json')) for h in ROOTS}
    N.Native=RecoveryNative
    cls=finish.adapt(V,TX.make_search(V,V.Search,idx),export=True,library=library)
    class Live(cls):
        def before(self):
            if not self.enabled or not self.pool:return
            old=len(self.frozen);used=[];declined=[]
            # Only replay dedicated side-search certificates up front. Trial graphs
            # with fully matching ranks stay lazy. Never credit a partial child.
            for row in sorted(metas[self.tag]['samples'],key=lambda z:len(z['path'].split())):
                q=V.moves(row['path']);k=V.board(q)
                if k in self.memo:continue
                if not V.scoped_room():raise RuntimeError('STOP')
                try:
                    if k.hex() in self.shallow:
                        # Preserve the main solver's choice on a duplicate position.
                        t,_=ledger.stage(V,self,q,self.shallow[k.hex()],{})
                        self.memo[k]=t
                    else:
                        t=ledger.replay(V,self,q,self.pool)
                        self.hold(q,t)
                except (ValueError,KeyError,IndexError,TypeError,OverflowError):
                    declined.append(row['path']);continue
                used.append(row['path'])
                def hydrate(p,z):
                    key=V.board(p)
                    if key in self.memo:return
                    self.memo[key]=z
                    if z[0]=='g':
                        for w,child in z[3].items():hydrate(p+bytes([z[1],w]),child)
                if t[0]=='g':
                    for w,child in t[3].items():hydrate(q+bytes([t[1],w]),child)
            self.extra.update(loaded_boards=len(self.memo),loaded_anchors=len(used),rank_extensions=len(self.frozen)-old)
            # An already verified first child is a useful ordering hint when the
            # root has no pinned move. It never replaces any White reply.
            if not self.h.get(V.board(self.p)):
                for g in self.shallow.values():
                    p=bytes(g['path'])
                    if len(p)==4 and p.startswith(self.p):
                        self.stage0.setdefault(V.board(self.p),[]).insert(0,p[2])
            # Old traversal lists can hit the 8500-record cap. Keep the latest
            # path separately in trace, and do not erase any old entries here.
            V.report(dict(event='v42-attached',root=V.seq(self.p),used=used,declined=declined,
                          metrics=dict(self.extra)))
        def run(self):
            self.before()
            return super().run()
    return Live

def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('--tag',default='library')
    arg.add_argument('--run',action='store_true')
    arg.add_argument('--wait-pid',type=int)
    a=arg.parse_args()
    if not a.run:
        runner(a.tag);return
    if a.wait_pid:
        require(a.wait_pid>1,'unsafe pid')
        stop=time.monotonic()+600
        V.report(dict(event='v42-wait',pid=a.wait_pid))
        while (Path('/proc')/str(a.wait_pid)).exists():
            current=C.read(C.STATE)
            require(C.allowed() and time.monotonic()<stop and current['round']==3 and current['width']==4,'wait guard')
            time.sleep(3)
    with (V.L.W/'supervisor.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        st=C.read(C.STATE);m=C.read(V.RUN/'manifest.json')
        require(st['state']=='paused' and m['active']==0 and st['width']==4 and st['round']==3 and
                st['reason'] in ('v40 本轮完成，保留断点','本轮没有新增进展，暂停') and
                not st.get('error') and not C.stats().get('error'),'guard: changed phase, pause, lock or previous error')
        V.Search=runner(a.tag)
        for h in ROOTS:
            z=read(X/('smoke-'+h+'.json'))
            require(z['tag']==a.tag and z['digest']==read(X/(a.tag+'-'+h+'.json'))['sha256']
                    and z['prefix'] and z['negative'],'smoke precondition')
        before=C.stats()
        with (V.L.W/'run.lock').open('a+') as guard:
            fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
            snapshot(X/('before-4-'+str(time.time_ns())))
        require(C.allowed(),'stop or disk')
        C.save('running','v42 复验子树，继续宽度 4，保留 35 手上限',4,before)
        try:V.run(1150,2100,1)
        except BaseException:
            C.save('paused','v42 求解器异常，保留断点',4);raise
        after=C.stats()
        why='v42 该轮完成，保留断点' if not after.get('error') else 'v42 该轮报错，保留断点'
        if after['width']>4:why='宽度 4 通过，暂停在下一宽度'
        C.save('paused',why,4,after)
        atomic(X/'round-4.json',dict(before=before,after=after,reason=why))
        if after.get('error'):raise RuntimeError(after['error'])
if __name__=='__main__':main()
