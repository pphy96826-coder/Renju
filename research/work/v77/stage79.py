from library79 import *
from bridge27 import fast
from scout79 import scan
from seven import query
def fetch(s):return json.loads(gzip.decompress((WORK/(s+'.json.gz')).read_bytes()))
def stage():
    base=unresolved(DATA/'transfer78')
    d=unresolved()
    recovered={key(g):g for q in d for g in base[q] if g not in set(d[q])}
    blocked={key(g):g for vs in d.values() for g in vs}
    for a,z in fetch('probes').items():
        if z['misses']>5:continue
        for w,t in z['exceptions']:
            if t:continue
            g=bytes.fromhex(a)+bytes([w])
            if key(g)not in blocked:recovered[key(g)]=g
    print('recollect',len(recovered),flush=True)
    qs={k:q for k,q in recovered.items()};solved={}
    with mp.get_context('fork').Pool(110)as pool:
        for k,t in pool.imap_unordered(fast,recovered.values(),chunksize=2):
            if t:solved[qs.pop(k).hex()]=t
        tr.write(WORK/'extra.json.gz',solved)
        print('quick',len(solved),'residual',len(qs),flush=True)
        hard={}
        for h,t,l in pool.imap_unordered(scan,[(q,[]) for q in qs.values()]):
            if t:hard[h]=t
        tr.write(WORK/'hard.json.gz',hard)
        print('hard',len(hard),flush=True)
if __name__=='__main__':stage()
