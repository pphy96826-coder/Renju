"""Offline fold and validation of width-8 proof DAGs. The source files are never edited."""
from __future__ import annotations
import argparse, ctypes as C, gzip, hashlib, json, os, sys, time, tempfile
import multiprocessing as mp
from pathlib import Path
from collections import Counter
from functools import lru_cache

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v73'))
from short70 import ROOT,VERSION,encoded
from independent70 import Board,BLACK,WHITE,FIVE,rules,require,unique
from seal73 import checked
lib=rules(str(ROOT/'libmate10.so'))
lib.winning_points.argtypes=[C.POINTER(C.c_uint8),C.c_int,C.POINTER(C.c_uint8)]
lib.winning_points.restype=None
PROFILE=bytes.fromhex('7c560c3fa315acc30e0acdc222796355a3c9ccfe13df10d880b9bcae8f208bfb')
RULE=hashlib.sha256((ROOT/'witness73.cpp').read_bytes()).hexdigest()
def close(b,w):
    x=abs(b%15-w%15); y=abs(b//15-w//15)
    return max(x,y)<=3 or max(x,y)==4 and min(x,y) in (0,4)
ZONE=[sum(1<<b for b in range(225) if close(b,w)) for w in range(225)]
def read(path):
    path=Path(path)
    raw=path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix=='.gz' else raw,object_pairs_hook=unique)
def sha(data):return hashlib.sha256(data).digest()
def key(p):return bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2]))
def mask(a,side):
    m=(C.c_uint8*225)()
    lib.winning_points(a.stones,side,m)
    return bytes(m)
def checknum(m):
    require(type(m)==int and 0<=m<225,'bad cell')
def put(a,m,area):
    checknum(m)
    require((area&(1<<m) or (not a.count and m==112)) and a.count<35 and not a.reason,'outside or terminal')
    require(lib.board_play(C.byref(a),m) and (not a.reason or (a.reason==FIVE and a.winner==BLACK)),'illegal or White win')
    return area | ZONE[m]
def replay_line(a,area,line):
    """Replay an entire continuous-four line, including the final two actual plies."""
    n0=a.count;white=0
    require(type(line)==list and len(line)>0,'empty VCF')
    for j,b in enumerate(line):
        last=j==len(line)-1
        area=put(a,b,area)
        if a.reason:
            require(last,'post-terminal moves')
            return a.count-n0,white
        ends=mask(a,BLACK)
        n=ends.count(1)
        require(n and 1 not in mask(a,WHITE),'counterwin or missing threat')
        white+=226-a.count # all real legal replies plus virtual White pass
        x=ends.index(1)
        if n>1:
            require(last and a.count+2<=35,'wrong VCF fork')
            y=ends.index(1,x+1)
            for u,v in ((x,y),(y,x)):
                q=Board.from_buffer_copy(a)
                after=put(q,u,area)
                put(q,v,after)
                require(q.reason==FIVE,'fork endpoint')
            return a.count-n0+2,white
        require(not last,'missing forced child')
        area=put(a,x,area)
    raise ValueError('empty VCF')
class Source:
    def __init__(self,c):
        g=c['graph'];self.path=bytes(g['path']);self.old=g['nodes']
        require(all(type(x)==int for x in g['path']) and len(self.path)%2==0 and 2<=len(self.path)<=34,'path')
        require(isinstance(self.old,list) and c.get('nodes',len(self.old))==len(self.old),'count')
        self.ranks={};self.orig={};self.boards={};self.lines={}
        a=Board();lib.board_init(C.byref(a));area=0
        for b in self.path:
            area=put(a,b,area);require(not a.reason,'bad prefix')
        self.digest,self.max_d=self.walk(0,self.path,a,area)
        require(self.digest==c['digest'] and len(self.orig)==len(self.old),'source digest/reachability')
    def walk(self,i,p,a,area):
        require(type(i)==int and 0<=i<len(self.old) and a.next==BLACK and not a.reason and a.count==len(p)<35,'index/turn')
        k=key(p)
        if i in self.boards:
            require(self.boards[i]==k and i in self.orig,'bad transposition')
            return self.orig[i]
        self.boards[i]=k
        z=self.old[i];data=z
        if 'white' in z:
            require(set(z)=={'black','order','white'},'branch type')
            b=z['black'];ws=z['order'];area=put(a,b,area)
            require(not a.reason,'post-win branch')
            q=p+bytes([b]);s=key(q)
            require(type(ws)==list and len(ws)==len(set(ws))==8 and set(z['white'])==set(map(str,ws)) and
                    self.ranks.setdefault(s,ws)==ws,'inconsistent or incomplete eight')
            kids={};d=0
            for w in ws:
                nxt=Board.from_buffer_copy(a)
                new=put(nxt,w,area)
                dig,sub=self.walk(z['white'][str(w)],q+bytes([w]),nxt,new)
                kids[str(w)]=dig;d=max(d,2+sub)
            data=dict(black=b,order=ws,children=kids)
        elif 'vcf' in z:
            require(set(z)=={'vcf'},'vcf data')
            d,w=replay_line(a,area,z['vcf']);self.lines[i]=w
        else:
            require(set(z)=={'black','terminal'} and z['terminal']=='B five','terminal')
            put(a,z['black'],area);require(a.reason==FIVE,'not five');d=1
        require(len(p)+d<=35,'over horizon')
        out=sha(PROFILE+sha(k)+encoded(data)).hex(),d
        self.orig[i]=out
        return out

def fold(src,budget=100000,expected=None):
    """When expected is supplied replay every selected proof, with no search on unfurled nodes."""
    require(type(budget)==int and 1<=budget<=100000,'budget')
    stats=Counter(original=len(src.old),original_max=len(src.path)+src.max_d)
    nodes={};depth={}
    def visit(i,p):
        if i in nodes:return depth[i]
        z=src.old[i];dig,d=src.orig[i];isvcf='vcf' in z
        b=z['vcf'][0] if isvcf else z['black']
        before=expected['nodes'][str(i)] if expected is not None else None
        can_try='white' in z or d>10
        hit=None
        if can_try and (before is None or 'short' in before):
            claim=checked(p,budget=budget,mode=2,locked=b)
            if claim['status']=='WIN':
                hit=claim['token']
                require(hit['b']==b and hit['d']<=min(10,35-len(p)),'solver mismatch')
                count=claim['checked']
                stats['proof_nodes']+=count['nodes'];stats['proof_white']+=count['white']
                if before is not None:require(encoded(before.get('short'))==encoded(hit),'proof digest or locked root changed')
        if hit:
            leaf=dict(short=hit,digest=dig)
            stats['short']+=1;stats['old_branches_cut' if not isvcf else 'long_vcf_shortened']+=1
            d=hit['d']
        elif 'white' in z:
            stats['branches']+=1;leaf=z
            d=max(2+visit(z['white'][str(w)],p+bytes([b,w])) for w in z['order'])
        else:
            leaf=dict(**z,d=d,foldFrom=max(0,d-9),digest=dig)
            if isvcf:
                stats['vcf' if d<=10 else 'vcf_suffix']+=1
                stats['vcf_white']+=src.lines[i]
            else:stats['terminal']+=1
        if 'white' not in z or hit:
            stats['leaves']+=1;stats['d'+str(min(d,9))]+=1
        nodes[i]=leaf;depth[i]=d
        return d
    stats['max_ply']=len(src.path)+visit(0,src.path)
    stats['retained']=len(nodes);stats['removed']=len(src.old)-len(nodes)
    stats['branches_before']=len(src.old)-len(src.lines)-sum('terminal' in z for z in src.old)
    require(stats['max_ply']<=35,'horizon')
    result=dict(format='fold74',source=src.digest,profile=PROFILE.hex(),path=list(src.path),
                nodes={str(i):nodes[i] for i in sorted(nodes)},stats=dict(stats),
                version=VERSION,checker=RULE,budget=budget)
    if expected is not None:require(encoded(result)==encoded(expected),'fold record mismatch')
    return result
def verify(c,record):
    source=c if isinstance(c,Source) else Source(c)
    return fold(source,record['budget'],record)['stats']
def atomic(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
    os.replace(f.name,path)
def run(spec):
    source,dest,budget,verify_only,skip=spec
    t=time.monotonic();c=read(source)
    src=Source(c);t1=time.monotonic()
    target=dest/(source.name.split('.')[0]+'.json.gz')
    if verify_only or (skip and target.exists()):
        doc=read(target)
        verify(src,doc)
    else:
        doc=fold(src,budget)
        atomic(target,gzip.compress(encoded(doc),compresslevel=4,mtime=0))
    end=time.monotonic()
    return dict(file=target.name,source=src.digest,path=src.path.hex(),replay_s=round(t1-t,3),fold_s=round(end-t1,3),
                bytes=target.stat().st_size,**doc['stats'])
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path,nargs='+')
    ap.add_argument('-o','--dest',type=Path,default=HERE/'results')
    ap.add_argument('-j','--jobs',type=int,default=1)
    ap.add_argument('--budget',type=int,default=100000)
    ap.add_argument('--verify',action='store_true')
    ap.add_argument('--resume',action='store_true')
    args=ap.parse_args()
    files=[]
    for p in args.input:
        files.extend(sorted([*p.glob('*.json.gz'),*p.glob('*.json')]) if p.is_dir() else [p])
    require(len(set(p.name.split('.')[0] for p in files))==len(files)>0,'non-unique target filenames')
    ready=[(p,args.dest,args.budget,args.verify,args.resume)for p in files]
    with mp.get_context('fork').Pool(args.jobs) as pool:
        for row in pool.imap_unordered(run,ready,chunksize=1):
            print(json.dumps(row,separators=(',',':')),flush=True)
if __name__=='__main__':main()
