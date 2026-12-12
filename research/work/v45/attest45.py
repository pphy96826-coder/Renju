"""Reopen each candidate from disk. Accept only complete independent original-judge replays."""
from extend45 import *
PROVEN=HOME/'verified'
def decode(w):
    record=read(HOME/(str(w)+'.json'))
    require(record['proof'] and record['w']==w and w not in AFTER and co(w)==record['white'],'label')
    raw=(HOME/(str(w)+'.json.gz')).read_bytes()
    require(sha(raw).hex()==record['sha256'],'archive')
    t=json.loads(gzip.decompress(raw))
    q=AFTER+bytes([w]);doc=compile_doc(q,t)
    require(len(doc['nodes'])==record['nodes'],'size')
    return doc,record
def one(w):
    require(running(),'stop')
    doc,rec=decode(w)
    n=cl.verify(doc,True)
    require(n==rec['nodes'],'unreachable')
    receipt=dict(white=co(w),path=seq(bytes(doc['path'])),nodes=n,source=rec['sha256'],graph=sha(cl.js(doc)).hex(),verified=True,first=co(doc['nodes'][0]['black']))
    atomic(PROVEN/(str(w)+'.json'),receipt)
    return n
def run(seconds,n):
    PROVEN.mkdir(exist_ok=True)
    start=time.monotonic()
    with mp.get_context('fork').Pool(n) as pool:
        while running():
            entries=[read(p) for p in HOME.glob('[0-9]*.json')]
            todo=sorted(r['w'] for r in entries if r['proof'] and not (PROVEN/(str(r['w'])+'.json')).exists())
            if todo:
                batch=todo[:n*4]
                result=pool.map(one,batch,chunksize=1)
                print('VERIFIED',len(result),sum(result),len(list(PROVEN.glob('*.json'))),flush=True)
            if time.monotonic()-start>seconds:break
            if not todo:
                if len(entries)==210 or seconds<=1:break
                time.sleep(2)
    print('DONE',len(list(PROVEN.glob('*.json'))))
if __name__=='__main__':
    with (A/'attest.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(int(sys.argv[1]),int(sys.argv[2]))
