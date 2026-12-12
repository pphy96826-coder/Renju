"""Retry a finite list of failed transfers. Restart a disconnected native engine once. Never retry a rejected proof as a transport error."""
from sweep46 import *
import pieces46
def retry(job):
    suffix=job[0];q=P7+moves(suffix);f=pieces46.folder/(q.hex()+'.json')
    for i in range(2):
        if not live() or piece_path(q).is_file() or f.exists():return
        try:return game(job)
        except RuntimeError as exc:
            if 'engine exited' not in str(exc):raise
            print('DISCONNECT',i+1,suffix,flush=True)
    if not f.exists():atomic(f,dict(suffix=suffix,n=0,error='engine exited twice',tries=[]))
def work():
    register(sys.argv[1]);jobs={};workers=int(sys.argv[2])
    previous={f.stem for folder in sys.argv[4:] for f in (OUT/folder).glob('*.json')}
    for prev in sys.argv[4:]:
        f=OUT/prev/'batch.json'
        if f.exists():previous.update((P7+moves(x[0])).hex() for x in read(f)['jobs'])
    for label in sys.argv[3].split(','):
        a=origin(label)
        for w in status(label)[0]:
            p=a+bytes([w]);src=OUT/('wave-'+label)/(str(w)+'.json')
            if not src.is_file() or read(src)['nodes'] or p.hex() in previous:continue
            if label=='g4main' and co(w)=='D11':continue
            jobs[board(p)]=(seq(p[7:]),63,1,'')
    atomic(pieces46.folder/'batch.json',dict(count=len(jobs),jobs=list(jobs.values())))
    print('BATCH',len(jobs),flush=True)
    with mp.get_context('fork').Pool(workers,maxtasksperchild=1) as pool:pool.map(retry,list(jobs.values()),chunksize=1)
    print('END',flush=True)
if __name__=='__main__':work()

