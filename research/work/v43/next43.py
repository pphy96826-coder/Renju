"""One additional bounded round on request, after an orderly v43 checkpoint only.
No background scheduler. No parameter means preflight, never a new run.
"""
from live43 import *
import warm43
def check_warm():
    t=read(Y/'warm43.json')
    require(t['ok'] and t['source']==warm43.ident() and t['budget_guard'] and t['prefix_guard'],'warm test')
def can_resume(st,m,previous):
    return bool(previous>=5 and st.get('state')=='paused' and st.get('round')==previous and
        st.get('reason')=='v43 本轮完成，保留断点' and not st.get('error') and st.get('width')==4 and
        m.get('active')==0 and m.get('width')==4 and m.get('max_ply')==35 and
        m['phases']['2']['complete'] and not m['phases']['4']['complete'])
def test():
    s=dict(state='paused',round=5,reason='v43 本轮完成，保留断点',width=4)
    m=dict(width=4,active=0,max_ply=35,phases={'2':{'complete':True},'4':{'complete':False}})
    require(can_resume(s,m,5) and not can_resume(s,m,4),'round')
    for f,x in [('state','running'),('error','failed'),('reason','unknown'),('width',8),('round',6)]:
        require(not can_resume(dict(s,**{f:x}),m,5),'unsafe state')
    for f,x in [('active',1),('width',8),('max_ply',39),('phases',{'2':{'complete':False}})]:
        require(not can_resume(s,dict(m,**{f:x}),5),'unsafe manifest')
def run(previous,warm=False):
    with (V.L.W/'supervisor.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        def guard():
            require(can_resume(read(C.STATE),read(MAIN/'manifest.json'),previous),'not a matching paused checkpoint')
            last=read(Y/('round-'+str(previous)+'.json'))
            require(last['reason']=='v43 本轮完成，保留断点' and not last['after'].get('error'),'bad prior round')
            require(room() and C.allowed() and not C.stats().get('error'),'stop, disk or driver error')
        guard();check();V.Search=configure()
        if warm:
            check_warm();V.Search=warm43.attach(V.Search)
        i=previous+1;outfile=Y/('round-'+str(i)+'.json')
        require(not outfile.exists(),'already recorded')
        with (V.L.W/'run.lock').open('a+') as driver:
            fcntl.flock(driver,fcntl.LOCK_EX|fcntl.LOCK_NB)
            guard()
            snapshot(Y/('before-'+str(i)+'-'+str(time.time_ns())))
        seed(35)
        g=Graph()
        try:
            with g.transaction() as db:
                db.execute("UPDATE task SET status='ready',priority=priority+2 WHERE profile=? AND status='open' AND attempts<3",(g.id,))
        finally:g.close()
        guard();before=C.stats()
        C.save('running','v43 共享证明图与 DF-PN，宽度 4，35 手',i,before)
        try:
            V.run(1150,2100,1)
            after=C.stats()
            why='v43 本轮完成，保留断点'
            if after.get('error'):why='v43 该轮报错，保留断点'
            elif after['width']>4:why='宽度 4 完成，暂停在下一宽度'
            elif not room() or not C.allowed():why='磁盘或暂停保护'
            atomic(outfile,dict(before=before,after=after,reason=why))
        except BaseException:
            C.save('paused','v43 搜索异常，保留断点',i)
            raise
        C.save('paused',why,i,after)
        if after.get('error'):raise RuntimeError(after['error'])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--resume-after',type=int)
    ap.add_argument('--warm',action='store_true')
    arg=ap.parse_args()
    test()
    if arg.resume_after is None:
        check();check_warm()
        st=read(C.STATE);m=read(MAIN/'manifest.json')
        print(js(dict(checks='passed',state=st['state'],round=st['round'],can_resume=can_resume(st,m,st['round']) and room() and C.allowed())))
    else:run(arg.resume_after,arg.warm)


