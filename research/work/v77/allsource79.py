"""Index all verified opening strategies, orientation agnostic. Proposals never imply acceptance."""
from snapshot78 import *
from transfer78 import transfer as tr
from collections import Counter,defaultdict
from sym.symmetry import pt,name
import gzip,multiprocessing as mp,marshal,time,os
INDEX=DATA/'donors79'
ROOTS=tuple(sorted(tr.reader.ROOTS | {tr.OPENING}))
def rows(a,b):
    if a=='E11':
        d=tr.SOURCE.read_bytes()
        require(hashlib.sha256(d).hexdigest()==tr.SHA,'E11')
        yield from json.loads(gzip.decompress(d))['proofs']
    else:
        digest=hashlib.sha256()
        for batch in tr.reader.blocks(DATA/(a+'.json.gz'),{},digest,512):
            yield from batch
        require(digest.hexdigest()==readfile(DATA/(b+'.json'))['sha256'],'source drift')
def build(pair):
    a,b=pair
    n=Counter()
    f=INDEX/(a+'.bin')
    with f.with_suffix('.tmp').open('wb')as out:
        for h,t,_ in rows(a,b):
            v=bytes.fromhex(h)
            q=v if t else v[:-1]
            require(q[:3]in ROOTS,'unknown opening')
            n[name(q[1])]+=1
            # Preserve the entire original position. The lookup will separately
            # try exact colours, White 2 substitution and a changed Black 3.
            marshal.dump((q,t if t else v[-1]),out,2)
    f.with_suffix('.tmp').replace(f)
    print(a,sum(n.values()),flush=True)
    return n
def prepare():
    s,ps,left=snapshot()
    require(not left,'not all eight')
    INDEX.mkdir(exist_ok=True)
    ps=ps+[('E11',None)]
    n=Counter()
    with mp.get_context('fork').Pool(12)as pool:
        for batch in pool.imap_unordered(build,ps):n.update(batch)
    require(len(n)==8,'source count')
    tr.write(INDEX/'manifest.json',dict(snapshot=s,counts=dict(n),files=[a for a,b in ps]))
    print(n,flush=True)
if __name__=='__main__':prepare()
