"""Store independently checked proofs against this exact path. All v46 evidence remains read-only."""
from probe47 import *
LIB=HOME47/'library';LIB.mkdir(exist_ok=True)
def path47(q):return LIB/(q.hex()+'.json')
def load47(q):
    f=path47(q)
    if f.is_file():
        z=read(f);raw=f.with_suffix('.json.gz').read_bytes()
        require(z['path']==seq(q) and z['key']==board(q).hex() and z['sha256']==sha(raw).hex() and z['original']==read(OUT/'scan.json')['judge'] and z['cap']==35,'bad source')
        return json.loads(gzip.decompress(raw))
    f=piece_path(q)
    if f.exists() and read(f)['path']==seq(q):return read_piece(q)
def legal47(q,r,pins):
    if len(q)%2 or not 8<=len(q)<=34 or q[:7]!=P7 or len(q)!=len(set(q)) or max(q)>=225:return False
    if V.extends_white_five(q):return False
    for i in range(2,len(q),2):
        p=q[:i];b=q[i];pin=pins.get(board(p))
        if (pin and pin[0]!=b) or not V.in_area(b,p):return False
        replies=check_action(r,p,b)
        if not replies or q[i+1] not in replies:return False
    return True
def save47(q,t,via):
    require(go(),'halt')
    r=Referee()
    try:require(legal47(q,r,V.proof_pins(True)),'illegal prefix')
    finally:r.close()
    t=json.loads(js(t));doc=compile_doc(q,t);n=cl.verify(doc,True)
    h=sha(cl.js(doc)).hex();f=path47(q)
    with (LIB/'write.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if f.exists():return read(f)['nodes']
        d=pack(t,f.with_suffix('.json.gz'))
        atomic(f,dict(path=seq(q),key=board(q).hex(),nodes=n,digest=h,sha256=d,cap=35,via=via,
                      first=co(t['black']) if 'black' in t else 'vcf',original=read(OUT/'scan.json')['judge']))
    return n
def known47(s,base):
    for f in LIB.glob(base.hex()+'*.json'):
        q=bytes.fromhex(f.stem);s.memo[board(q)]=load47(q)
def job(pair):
    if not go():return
    q,order,secs,scale=pair;f=folder/(q.hex()+'.json')
    if load47(q) or f.exists():return
    C.init();batch=Batch();start=time.monotonic()
    try:
        for rep in range(2):
            try:
                with tempfile.TemporaryDirectory(dir=HOME47) as td:
                    e=RecoveryNative(Path(td)/'probe.tape')
                    try:
                        e.e.game_ply_cap=35
                        s=Seek(e,batch,{},start+secs,scale);s.start=len(q);known47(s,q)
                        t=s.search(q,s.dead,moves(order) if order else None)
                    finally:e.close()
                break
            except RuntimeError as exc:
                if 'engine exited' not in str(exc):raise
                t=None
        n=0;why=None
        if t:
            try:n=save47(q,t,folder.name)
            except ValueError as exc:why=str(exc)
        elapsed=round(time.monotonic()-start,3)
        z=dict(path=seq(q),n=n,seconds=elapsed,tries=s.tried,stats=dict(s.stats),batch=dict(batch.count),invalid=why)
        atomic(f,z)
        print('JOB',seq(q[15:]),n,elapsed,why,flush=True)
    finally:C.judge.close();batch.close()
def run47(name,jobs,workers):
    global folder
    ready();folder=HOME47/name;folder.mkdir(exist_ok=False)
    tasks=[x for x in jobs if not load47(x[0])]
    atomic(folder/'batch.json',[dict(p=seq(q),order=opt,seconds=secs,scale=scale) for q,opt,secs,scale in tasks])
    print('BATCH',len(tasks))
    with mp.get_context('fork').Pool(workers,maxtasksperchild=1) as pool:pool.map(job,tasks,chunksize=1)
    print('END')
def mainrow(tag):return read(HOME47/'deep'/(tag+'.json'))['opts'][0]
def missing47(row):
    a=moves(row['after'])
    return [w for w in row['points'] if not load47(a+bytes([w]))]
if __name__=='__main__':
    tasks=[]
    for tag in ['right','left']:
        row=mainrow(tag);a=moves(row['after'])
        for w in row['points']:
            q=a+bytes([w])
            tasks.append((q,'',72,1))
    run47('first',tasks,7)



