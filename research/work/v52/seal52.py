"""Publish a data-only delta. Preserve all registered parents across alternate lines."""
from base52 import *
import offset51
def run(dest,repair,stage,patch,axis):
    f=restore52()
    repair=read(HOME52/(repair+'.json'))
    require(repair['base']==BASE,'history')
    standard=repair['inputs']+repair['labels']
    if dest!='test':
        series=read(HOME52/'prefix.json')
        require(series['base']==BASE and len(series['labels'])==4,'prefix unfinished')
        standard+=series['labels']
    paths=[bytes.fromhex(h) for h in read(M/'frontier.json')['paths']]
    original=set(map(rt,paths))
    merged={};labels=axis+standard+[name for k in patch for name in ('recheck-'+k,'patch-'+k)]
    def collect(label):
        found=set()
        for doc in pack(str(HOME52/label)):
            for row in doc['proofs']:
                g=row['graph'];seen=set()
                def visit(q,j):
                    if j in seen:return
                    seen.add(j);k=rt(q);n=g['nodes'][j]
                    if k in original:found.add(k)
                    for w,c in n.get('white',{}).items():visit(q+bytes([n['black'],int(w)]),c)
                visit(bytes(g['path']),0)
        return found
    for name in labels:
        keys=collect(name);merged[name]=[p.hex() for p in paths if rt(p) in keys]
    for name in stage:
        require((HOME52/name/'index.json').is_file(),'unstaged')
    guard52();seal51.HOME51=HOME52;offset51.HOME51=HOME52;seal51.SNAP=BASE
    seal51.seal(f,dest,labels,stage,axis+['patch-'+k for k in patch])
    root=HOME52/dest;meta=read(root/'delta.json')
    require(set(meta['closed'])==set().union(*map(set,merged.values())),'support mismatch')
    atomic(root/'support.json',dict(base=BASE,profile=ident8(),labels=merged,standard=standard,axes=axis,patch=patch))
    atomic(HOME52/('sealed-'+dest+'.json'),dict(release=dest,base=BASE,sha256=sha((root/'delta.json').read_bytes()).hex()))
    print('SUPPORT',[(s,len(ds)) for s,ds in merged.items()],flush=True)
if __name__=='__main__':
    def args(i):return [] if sys.argv[i]=='-' else sys.argv[i].split(',')
    run(sys.argv[1],sys.argv[2],args(3),args(4),args(5))


