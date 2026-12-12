"""Publish a new consistent backup after draining asynchronous receipts. Never replace previous backups."""
from finish44 import *
import gzip
def seal():
    dest=D/'sealed-6'
    require(next43.can_resume(read(C.STATE),read(MAIN/'manifest.json'),6) and not C.stats()['error'],'state')
    src=D/'end-6'/'checkpoint'
    require(all(sha((src/k).read_bytes()).hex()==v for k,v in read(src/'hashes.json').items()),'backup')
    dest.mkdir(exist_ok=False)
    E.Y=dest
    E.export()
    info=read(dest/'snapshot.json')
    receipts={(x['path'],x.get('digest')) for x in info['tasks'] if x['status']=='verified'}
    for f in D.glob('synced-*.json'):
        for row in read(f):require((row['path'],row['digest']) in receipts,'outstanding receipts')
    r=Referee()
    try:
        main=read(D/'parent-7052.json')
        data=(D/main['file']).read_bytes()
        require(sha(data).hex()+'.json.gz'==main['file'],'archive')
        item=json.loads(gzip.decompress(data))
        live=read(MAIN/'7052-progress.json')['ranks']
        ext={k:v for k,v in item['ranks'].items() if len(live.get(k,[]))<len(v)}
        require(all(live.get(k,[])[:len(v)]==v[:len(live.get(k,[]))] for k,v in item['ranks'].items()),'conflict')
        p=bytes(item['graph']['path'])
        n=verify(r,p,item['graph'],4,collections.ChainMap(ext,live),V.proof_pins(True),35)
        require(n==main['nodes'] and (seq(p),item['digest']) in receipts,'missing J8')
        atomic(dest/'seal.json',dict(nodes=n,required_extensions=len(ext),verified_tasks=len(receipts),ref=main['file'],sync=True))
        print('SEALED',n,len(ext),len(receipts))
    finally:r.close()
if __name__=='__main__':
    from contextlib import ExitStack
    with ExitStack() as stack:
        for k in [V.L.W/'supervisor.lock',V.L.W/'run.lock',Y/'zones.lock',D/'sync.lock']:
            f=stack.enter_context(k.open('a+'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(ok(),'stop');seal()
