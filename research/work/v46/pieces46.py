"""Proof jobs identified by the exact board and remaining total move cap."""
from seek46 import *
from options46 import SITES
M=OUT/'pieces';M.mkdir(exist_ok=True)
def piece_path(p):
    return M/(sha(board(p)).hex()+'.json')
def read_piece(p):
    f=piece_path(p)
    if not f.exists():return
    z=read(f);require(z['key']==board(p).hex() and z['original']==read(OUT/'scan.json')['judge'] and z['cap']==35,'incompatible')
    raw=f.with_suffix('.json.gz').read_bytes()
    require(sha(raw).hex()==z['sha256'],'wrong piece')
    return json.loads(gzip.decompress(raw))
def keep_piece(p,t,why):
    f=piece_path(p);t=json.loads(js(t));doc=compile_doc(p,t);n=cl.verify(doc,True)
    with (M/'install.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX)
        if f.exists():return read(f)['nodes']
        dg=pack(t,f.with_suffix('.json.gz'))
        z=dict(path=seq(p),key=board(p).hex(),cap=35,nodes=n,first=co(t['black']) if 'black' in t else 'vcf',
               original=read(OUT/'scan.json')['judge'],digest=sha(cl.js(doc)).hex(),sha256=dg,via=why)
        atomic(f,z)
    return n
def seed(x):
    file=OUT/'rank'/(str(x)+'.json.gz');raw=file.read_bytes()
    require(sha(raw).hex()==read(file.with_suffix(''))['sha256'],'rank')
    rows=json.loads(gzip.decompress(raw))['rows'];done={}
    def build(k):
        if k in done:return done[k]
        r=rows[k]
        if 'leaf' in r:t=r['leaf']
        else:t=dict(black=r['black'],groups=r['groups'],subs={w:build(c) for w,c in r['children'].items()})
        done[k]=t;return t
    for k,r in rows.items():
        if r['solved']:build(k)
    return {bytes.fromhex(k):v for k,v in done.items()}
def install(s,p):
    if p[7] in (111,127):s.memo.update(seed(p[7]))
    f=OUT/'seek'/(str(p[7])+'.json.gz')
    if f.exists():
        raw=f.read_bytes()
        require(sha(raw).hex()==read(f.with_suffix(''))['sha256'],'memo')
        for k,v in json.loads(gzip.decompress(raw)).items():s.memo.setdefault(bytes.fromhex(k),v)
    for f in M.glob('*.json'):
        z=read(f);q=moves(z['path'])
        if p[7] in q[1::2] and len(q)>=len(p):s.memo[board(q)]=read_piece(q)
def game(job):
    suffix,secs,scale,forced=job
    p=P7+moves(suffix)
    if not live() or piece_path(p).exists():return
    C.init();batch=Batch()
    try:
        start=time.monotonic()
        require(len(set(p))==len(p) and len(p)%2==0 and not V.extends_white_five(p),'bad position')
        with tempfile.TemporaryDirectory(dir=OUT) as td:
            e=RecoveryNative(Path(td)/'sub.tape')
            try:
                e.e.game_ply_cap=35
                s=Seek(e,batch,bank,start+secs,scale);s.start=len(p)
                install(s,p)
                opts=list(moves(forced)) if forced else None
                t=s.search(p,s.dead,opts)
            finally:e.close()
        n=0;error=None
        if t:
            try:n=keep_piece(p,t,'search '+folder.name)
            except ValueError as ex:error=str(ex)
        z=dict(suffix=suffix,n=n,seconds=time.monotonic()-start,native=dict(s.stats),hot=dict(batch.count),tries=s.tried,error=error)
        atomic(folder/(p.hex()+'.json'),z)
        print('PIECE',suffix,n,round(z['seconds'],2),dict(s.stats),error,flush=True)
    finally:batch.close();C.judge.close()
def register(name):
    global folder,bank
    ready();folder=OUT/name;folder.mkdir(exist_ok=False);bank=inventory()
def run(jobs,num):
    print('BATCH',len(jobs),flush=True)
    with mp.get_context('fork').Pool(num,maxtasksperchild=1) as pool:pool.map(game,jobs,chunksize=1)
    print('END')
if __name__=='__main__':
    register('first')
    jobs=[(SITES['i10'],135,1,'I8 F8 E6 E8'),(SITES['d10'],130,1,'I8 G5 H6 I10'),
          (SITES['g8'],120,1,'I5 F8 E9 J4'),('I8 G8 I10',110,1,'I7 E6 D5 F8'),('I8 G8 E6',100,1,''),
          (SITES['h11']+' H11 A15',52,1,''),(SITES['h11']+' H11 G6',65,1,''),(SITES['h11']+' H11 I6',55,1,''),
          ('G8 H6 H7 I6 A15',70,1,''),('G8 H6 H7 I6 E10',70,1,'')]
    run(jobs,6)
