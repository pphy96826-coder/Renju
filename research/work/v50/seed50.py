from pathlib import Path
import sys,os,hashlib,json,gzip,sqlite3,shutil
U=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(U.parent/'solver-v49'/'src'))
from priority8 import *
import stitch8,cascade49,repair8
BACK=U/'prior'
F4=J8/'fold4'
NEWDB=U/'order.sqlite'
def safe():
    return live8() and not (U/'STOP').exists() and shutil.disk_usage(U).free>3000*1024**2
def checks():
    m,idx=guard8()
    require(safe() and read(import47.driver.STATE)['round']==14,'stopped')
    for f,h in [('pressure','c4a64439a25b7b98bb47b995d9964fe504a01d1fe336aac574663ed5ec47ac35'),('delta','09b8132e5a01059cccbd0dc1b0fe791f7b829e8e3261f99af73089a49763aa19'),('frontier','2c7fd4d5e7d5bf57ef1472fd55303f4d2a0d07793aaab47dfc36cdd0f609ae3b'),('index','4e2286b7abb64abe1c5a3c967ac65b40a570ca8baa2b429a3965a78c56e33012')]:
        require(sha((F4/(f+'.json')).read_bytes()).hex()==h,'predecessor moved')
def prior():
    checks();t0=time.monotonic();f=restart3()
    supplements(f);attach8(f,['priority'])
    deep8.existing=set(map(rt,f.frontier()))
    internal(f,['priority']);f.propagate()
    d=read(F4/'delta.json')
    require(len(f.ready)==38842 and len(f.maximal)==d['roots'] and report8(f)['rows']==read(F4/'pressure.json')['rows'],'prior')
    require(set(map(rt,f.frontier()))==set(rt(bytes.fromhex(q)) for q in read(F4/'frontier.json')['paths']),'frontier')
    print('BASE',len(f.ready),len(f.gaps),len(f.frontier()),round(time.monotonic()-t0,1),flush=True)
    return f
def setup(f):
    repair8.forest=f;repair8.profile=bytes.fromhex(ident8())
    repair8.STORE=NEWDB;stitch8.STORE=NEWDB
    if not NEWDB.exists():
        tmp=NEWDB.with_suffix('.new')
        with sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(tmp) as dest:src.backup(dest)
        src.close();dest.close();tmp.replace(NEWDB)
    start_db();supplements(f)
def scout(p):
    require(safe(),'stopped')
    with tempfile.TemporaryDirectory(dir=U) as td:
        n=RecoveryNative(Path(td)/'tape');n.e.game_ply_cap=35
        try:
            rows,tape=n.step(p,4400,4)
            print('SCOUT',seq(p),[(co(x['move']),x['eval'],seq(x['pv'][:5])) for x in rows],flush=True)
            return dict(path=p.hex(),rows=rows)
        finally:n.close()
def targets():
    out=[]
    for r in read(F4/'pressure.json')['rows']:
        for s in r['white4']:
            if s['pending']==2 and len(s['missing'].split())==2:
                a=moves(' '.join(['H8',r['white'],r['black'],s['white'],s['black']]))
                out.extend(a+bytes([w]) for w in moves(s['missing']))
    require(len(out)==10,'targets')
    return out
if __name__=='__main__':
    checks()
    with mp.get_context('fork').Pool(10) as pool:rows=pool.map(scout,targets())
    atomic(U/'scout.json',rows)
    f=prior();setup(f)
    require(set(map(rt,targets()))<=set(map(rt,f.frontier())),'outside frontier')
    atomic(U/'seed.json',dict(profile=ident8(),count=len(f.trees),open=len(f.gaps),roots=len(f.maximal),frozen=len(f.rank)))
    print('READY',len(f.trees),len(f.rank),flush=True)
