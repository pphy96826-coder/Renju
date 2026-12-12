"""Collect only actual Black-5 moves from the physical proof streams, not from search logs."""
from snapshot78 import *
from verify77 import blocks,key
import multiprocessing as mp
def one(pair):
    a,b=pair
    depths=readfile(DATA/(b+'.json'))['depths']
    ids={}
    for h in depths:ids.setdefault(key(bytes.fromhex(h)),[]).append(h)
    data={};digest=hashlib.sha256()
    for batch in blocks(DATA/(a+'.json.gz'),{},digest,256):
        for h,t,_ in batch:
            if len(h)!=(8 if t else 10):continue
            q=bytes.fromhex(h)
            p=q if t else q[:-1]
            for v in ids.get(key(p),[]):data[v]=t[-1][0]if t else q[-1]
    require(data.keys()==depths.keys() and digest.hexdigest()==readfile(DATA/(b+'.json'))['sha256'],(a,len(data),len(depths),list(depths.keys()-data.keys())[:3]))
    return data
if __name__=='__main__':
    _,ps,missing=snapshot()
    require(not missing,'source incomplete')
    choices={}
    with mp.get_context('fork').Pool(10)as pool:
        for results in pool.imap_unordered(one,ps):choices.update(results)
    require(len(choices)==1554,'index')
    (DATA/'b5index.json').write_text(json.dumps(choices,sort_keys=True))
    print('checked',len(choices))
