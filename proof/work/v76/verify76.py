"""Standalone reader. No search algorithm, old coverage, or engine scores needed."""
import sys,hashlib,gzip,json,time,argparse,multiprocessing as mp
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v75'),str(HERE.parent/'math_proof')]
from kill.api import verify,FORMAT,_digest
from reference import ALL,judge,OK,FIVE,FIVE_AT,bits,completions
DATA=HERE/'results'
PREFIX=bytes((112,64,128))
SCOPE='2a5c5399b18f257a3a685b5a3f5b72a8ef5c3a6b44d794c388ea898315f45c84'
def need(v,why):
    if not v:raise ValueError(why)
def reflect(x):return x%15*15+x//15
def canon(q):
    B=W=Br=Wr=0
    for p in q[0::2]:B|=1<<p;Br|=1<<reflect(p)
    for p in q[1::2]:W|=1<<p;Wr|=1<<reflect(p)
    return min((B,W),(Br,Wr))
def near(p,q):
    x,y=abs(p%15-q%15),abs(p//15-q//15)
    return max(x,y)<=3 or (max(x,y)==4 and (x==0 or y==0 or x==y))
def coord(v):return chr(65+v%15)+str(15-v//15)
def seq(q):return ' '.join(map(coord,q))
def parent(a):
    need(a.startswith(PREFIX) and len(a)%2 and len(a)<=33 and max(a)<225 and len(set(a))==len(a),'bad parent')
    B=W=0
    for i,x in enumerate(a):
        if i%2==0:
            need((not i or any(near(x,k) for k in a[:i])) and judge(B,W,x)[0]==OK,'invalid black prefix')
            B|=1<<x
        else:
            W|=1<<x
            need(not any(W&s==s for s,_ in FIVE_AT[x]),'white already won')
    need(not completions(W,B,False),'white has a winning move')
    return (ALL&~(B|W)),completions(B,W)
def check_leaf(pair):
    h,t=pair
    q=bytes.fromhex(h)
    need(q.startswith(PREFIX)and len(q)>=4,'wrong game')
    z=dict(p=h,b=t[-1][0],d=t[-1][1],nodes=t,format=FORMAT)
    z['sha256']=_digest(z)
    r=verify(q,z,19)
    return r['nodes'],r['white'],r['passes'],r['full']
def audit(n,path=DATA/'proof76.json.gz',save=True):
    started=time.monotonic()
    raw=path.read_bytes()
    doc=json.loads(gzip.decompress(raw))
    need(doc['format']=='E11-all-76','profile')
    scope_raw=(DATA/'scope.json').read_bytes()
    need(hashlib.sha256(scope_raw).hexdigest()==SCOPE,'scope')
    scope=json.loads(scope_raw)
    leaves=[];table={};hist=Counter();sources=Counter()
    for h,t,src in doc['proofs']:
        p=bytes.fromhex(h)
        if t is None:
            need(len(p)%2==1 and len(p)>=5,'invalid parent');q=p[:-1]
        else:
            need(type(t)is list and t and len(p)%2==0,'invalid token')
            q=p;leaves.append((h,t));hist[t[-1][1]]+=1
        k=canon(q)
        need(k not in table,'duplicate decision')
        table[k]=(p,t)
        sources[src]+=1
    print('checking',len(table),len(leaves),flush=True)
    # Validate every selected tactic from its actual legal prefix. No masks or
    # implicit claims from search are trusted. Check all white points and pass.
    with mp.get_context('fork').Pool(n)as pool:
        sums=[0]*4
        for i,stats in enumerate(pool.imap_unordered(check_leaf,leaves,chunksize=4),1):
            for j,v in enumerate(stats):sums[j]+=v
            if i%5000==0:print('leaf',i,round(time.monotonic()-started,2),flush=True)
    # AND nodes are expanded for every physical empty cell. Both colour sets
    # must match, up to the diagonal reflection fixing H8, E11 and I7.
    visited=set();dist={};branches={};refs=Counter()
    def solve(q):
        key=canon(q)
        need(key in table,'missing response '+seq(q))
        p,t=table[key];src=p if t else p[:-1]
        if not (set(q[::2])==set(src[::2]) and set(q[1::2])==set(src[1::2])):
            need(set(q[0::2])==set(map(reflect,src[0::2]))and set(q[1::2])==set(map(reflect,src[1::2])),'bad mirror')
            refs['mirrored']+=1
        elif q!=src:refs['reordered']+=1
        else:refs['exact']+=1
        if key not in visited:
            d=t[-1][1]if t else expand(p)
            need(len(q)+d<=35 and d>0 and d%2,'distance')
            dist[key]=d;visited.add(key)
        return dist[key]
    def expand(a):
        if a in branches:return branches[a]
        m,ends=parent(a)
        longest=0
        for w in bits(m):
            # An additional White stone cannot alter an existing exact five
            # completion at another square. Check the actual completion again.
            avail=ends&~(1<<w)
            if avail:
                b=(avail&-avail).bit_length()-1
                need(judge(sum(1<<i for i in a[::2]),sum(1<<i for i in a[1::2])|(1<<w),b)[0]==FIVE,'forced end')
                refs['immediate']+=1;d=1
            else:d=solve(a+bytes([w]))
            longest=max(longest,d)
        need(len(a)+1+longest<=35,'parent too deep')
        branches[a]=longest+2
        return longest+2
    depth=expand(PREFIX)+2
    root_seen=len(visited);root_parents=len(branches)
    counts=Counter();scope_ids=set()
    for j,h,m in scope:
        a=bytes.fromhex(h);old=int(m,16)
        need(j not in scope_ids and old>0 and not old&~(ALL^sum(1<<x for x in a)),'scope row')
        scope_ids.add(j)
        expand(a)
        counts.update(checked=225-len(a),previously_open=old.bit_count())
    need(len(scope_ids)==54 and counts['previously_open']==3103,'scope count')
    need(visited==set(table),'unreachable data')
    result=dict(sha256=hashlib.sha256(raw).hexdigest(),opening=seq(PREFIX),absolute_bound=depth,
        white4=222,parents=len(scope),decisions=len(table),root_reachable=root_seen,root_parents=root_parents,
        upper=len(branches),leaves=len(leaves),hist=hist,sources=sources,lookup=refs,
        nodes=sums[0],white_with_pass=sums[1],passes=sums[2],quiet=sums[3],**counts)
    if save:
        (DATA/'verified.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('PASS',result,round(time.monotonic()-started,3),flush=True)
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('-j',type=int,default=4)
    audit(p.parse_args().j)
