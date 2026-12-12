"""Compare the set judge with the project C referee on a finite corpus."""
from reference import judge,completions,OK,FIVE,LONG,FOURS,THREES,bits
from cover import check,lib,json,src,hashlib,digest,point
from counterexamples import cell
from ctypes import c_uint8
from collections import Counter
from random import Random
def compare(B,W,p,counts):
    a=(c_uint8*225)()
    for x in bits(B):a[x]=1
    for x in bits(W):a[x]=2
    r,protected=judge(B,W,p)
    check(bool(lib.line_wins(a,p,1))==(r==FIVE),'five')
    check(bool(lib.point_foul(a,p))==(r>FIVE),f'ban {B:x} {W:x} {point(p)} {r}')
    counts[r]+=1
    return r,protected
def corpus():
    raw=src.read_bytes();check(hashlib.sha256(raw).hexdigest()==digest,'wrong graph')
    g=json.loads(raw)['graph'];nodes=g['nodes'];seen={};counts=Counter()
    def walk(i,B,W):
        if i in seen:
            check(seen[i]==(B,W),'alias');return
        seen[i]=(B,W);z=nodes[i]
        if 'vcf' not in z:
            b=z['black'];r,_=compare(B,W,b,counts)
            check(r==OK,'internal');B|=1<<b
            for w,j in z['white'].items():walk(j,B,W|(1<<int(w)))
            return
        for b in z['vcf']:
            r,_=compare(B,W,b,counts);check(r<=FIVE,'forbidden VCF')
            if r==FIVE:return
            B|=1<<b
            # Only windows through b would suffice except for pre-existing threats.
            bs=completions(B,W)
            check(bs and not completions(W,B,False),'invalid forced line')
            if bs&(bs-1):return
            W|=bs
        raise ValueError('unfinished')
    check(g['path']==[112,64],'prefix');walk(0,1<<112,1<<64)
    check(len(seen)==len(nodes),'nodes')
    print('graph',len(seen),sum(counts.values()),sorted(counts.items()),flush=True)
def synthetic():
    rng=Random(7301);counts=Counter()
    p=list(map(cell,'H8 A1 K8 C3 I7 E2 I10 F4 J6 O15 J7 J5 J9'.split()))
    B=sum(1<<x for x in p[::2]);W=sum(1<<x for x in p[1::2])
    r,mask=compare(B,W,cell('I8'),counts)
    check(r==OK and mask&(1<<cell('J10')),'protected gap')
    check(compare(B,W|1<<cell('J10'),cell('I8'),counts)[0]==THREES,'third example')
    for _ in range(25000):
        t=rng.randrange(225);occupied=1<<t;B=W=0
        # Dense synthetic positions include terminal and unreachable inputs.
        for x in rng.sample(range(225),rng.randrange(20,175)):
            if x==t:continue
            occupied|=1<<x
            if rng.randrange(3):B|=1<<x
            else:W|=1<<x
        r,mask=compare(B,W,t,counts)
        E=rng.getrandbits(225)&~(occupied|mask)
        check(compare(B,W|E,t,counts)[0]==r,'dependency')
    print('synthetic',sum(counts.values()),sorted(counts.items()),flush=True)
if __name__=='__main__':
    synthetic()
    corpus()
