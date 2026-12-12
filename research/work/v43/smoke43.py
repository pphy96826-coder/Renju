"""Exercise all four integrated workers with private checkpoints, tapes and traces."""
from live43 import *

def smoke(h):
    root=bytes.fromhex(h)
    old=read(MAIN/(h+'-progress.json'))
    with tempfile.TemporaryDirectory(dir=Y) as d:
        folder=Path(d)
        V.RUN=N.STATE=folder
        for flag in MAIN.glob('*.enabled'):shutil.copyfile(flag,folder/flag.name)
        atomic(folder/(h+'-progress.json'),old)
        s=V.Search(root,4,70,140);s.trace=folder/'trace.json';s.dfpn_secs=12
        try:
            key=s.graph.id
            with s.graph.transaction() as db:
                db.execute("INSERT OR IGNORE INTO task VALUES(?,?,?,'ready','',0,0,NULL,'')",(key,root,-1))
                db.execute("UPDATE task SET status='ready' WHERE profile=? AND path=? AND status='open'",(key,root))
            s.before()
            require(s.gstats['dfpn_jobs'] and s.memo,'bootstrap')
            s.dead=time.monotonic()+6
            t=s.phase_search(root,17)
            if t:verify(s.r,root,V.plan_json(root,t),4,s.frozen,s.h,35)
            s.save(force=True)
            z=read(s.snap)
            require(all(z['ranks'][k][:len(v)]==v for k,v in old['ranks'].items()),'prefix')
            require(s.trace.parent==folder and s.snap.parent==folder and s.cache.parent==folder,'path')
            info=dict(ok=True,dfpn=s.gstats['dfpn_jobs'],signature=signature(),stats=dict(s.gstats),
                    visits=s.visits,root=seq(root),ranks=len(z['ranks']))
            print('SMOKE',info,flush=True)
        finally:s.exports.clear();s.done()
        atomic(Y/('smoke-'+h+'.json'),info)
if __name__=='__main__':
    V.Search=configure()
    with mp.get_context('fork').Pool(4) as pool:pool.map(smoke,sys.argv[1:] or ROOTS)
    print('ALL OK')

