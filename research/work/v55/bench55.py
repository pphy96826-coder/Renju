"""Prospective comparison on *all* open positions, including earlier replies."""
from base55 import *
from engine51 import Follow
from collections import defaultdict
def copy_db(src,dst):
    require(not dst.exists(),'would overwrite existing rank store')
    with sqlite3.connect(src.as_uri()+'?mode=ro',uri=True) as a,sqlite3.connect(dst) as b:a.backup(b)
    a.close();b.close()
def design(f):
    rank=ranks55();by=defaultdict(list)
    for p in f.frontier():
        i,depth,*_=rank[rt(p)]
        by[i,depth].append(p)
    hands=[[],[]]
    for k,ps in sorted(by.items()):
        s=min(range(2),key=lambda i:len(hands[i]))
        for j,p in enumerate(sorted(ps,key=lambda q:sha(b'v55'+q))):hands[(j+s)%2].append(p)
    for a in hands:a.sort(key=lambda p:sha(p+b'v55'))
    require(sum(map(len,hands))==414 and all(len(a)==207 for a in hands),'split')
    return hands
def batch(f,arm,idx,typ):
    guard55();tag=arm+str(idx);folder=HOME55/tag;db=HOME55/(tag+'.sqlite')
    hands=design(f);p=hands[idx]
    require(not folder.exists(),'existing run')
    copy_db(DB55,db);repair8.STORE=seed50.stitch8.STORE=db
    solve50.Adaptive=typ
    work(f,str(folder),p,{},6,1250,12)
    require(read(folder/'summary.json')['complete'],'incomplete')
    print('END',tag,flush=True)
if __name__=='__main__':
    f=restore55();active55(f)
    if sys.argv[1:] == ['first']:
        atomic(HOME55/'split.json',dict(profile=ident8(),base=HASH54,groups=[[p.hex() for p in a] for a in design(f)]))
        batch(f,'prior',0,Follow)
    elif sys.argv[1:]==['second']:batch(f,'prior',1,Follow)
