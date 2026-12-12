from root48 import *
C=import47.driver;R13=HOME48/'r13';END13=J/'end-13';CP=END13/'checkpoint';RAW=CP/'width-v21'
@contextlib.contextmanager
def locks():
    with (V.L.W/'supervisor.lock').open('a+') as a,(V.L.W/'run.lock').open('a+') as b:
        for f in (a,b):fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
def guard():
    rules();st=read(C.STATE);m=read(MAIN/'manifest.json')
    require(next43.can_resume(st,m,13) and C.allowed() and st['closed']==3 and not st['error'],'driver')
    require(read(R13/'completed.json')==read(Y/'round-13.json') and read(Y/'round-13.json')['after']==C.stats(),'summary')
    rs=m['phases']['4']['results']
    require(set(rs)==set(ROOTS) and all((h!='7061')==bool(t.get('closed') and t.get('receipt')) for h,t in rs.items()),'manifest')
    return m
def ends():
    with locks():
        m=guard();END13.mkdir(exist_ok=True)
        if not CP.exists():snapshot(CP)
        for k,d in read(CP/'hashes.json').items():require(sha((CP/k).read_bytes()).hex()==d,k)
        logs=(HOME48/'round13.log').read_text()
        require('Traceback' not in logs and 'Error:' not in logs and 'width28-worker-transport' not in logs,'error in driver')
        r=read(Y/'round-13.json')
        trace={'state':read(C.STATE),'summary':r,'roots':{},'utc':time.strftime('%F %T UTC',time.gmtime())}
        before,=Y.glob('before-13-*')
        for h in ROOTS:
            f=h+'-progress.json';require((RAW/f).read_bytes()==(MAIN/f).read_bytes(),'drift')
            new=read(RAW/f);prior=read(before/'width-v21'/f)
            require(all(new['ranks'][k][:len(v)]==v for k,v in prior['ranks'].items()),'prefix')
            trace['roots'][h]=dict(prefix=True,before=len(prior['ranks']),after=len(new['ranks']),choices=len(new['choices']),closed=m['phases']['4']['results'][h]['closed'])
        atomic(END13/'audit.json',trace);print('END',trace['utc'],trace['roots'],flush=True)
if __name__=='__main__':ends()

