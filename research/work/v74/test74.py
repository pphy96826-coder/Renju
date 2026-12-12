"""Independent whole-board line oracle, determinism tests and timing."""
import argparse, hashlib, json, random, statistics, time
from collections import Counter
from pathlib import Path
from tactical74 import Move, Ranker, pack
HERE=Path(__file__).resolve().parent
def sample(root):
    rows={}
    for i in range(9):
        f=root/f'q{i:03d}.json'
        for paths in json.loads(f.read_bytes())['frontier'].values():
            for h in paths:
                p=bytes.fromhex(h)
                if 20<=len(p)<=32:
                    key=(p[:2],tuple(sorted(p[::2])),tuple(sorted(p[1::2])))
                    rows.setdefault(key,p)
    return [rows[k].hex() for k in sorted(rows)]

def lines():
    five=[[] for _ in range(225)]
    four=[[] for _ in range(225)]
    def square(x,y):return 1<<(15*y+x) if 0<=x<15 and 0<=y<15 else 0
    for n in [4,5]:
        for axis,(dx,dy) in enumerate([(1,0),(0,1),(1,1),(1,-1)]):
            for x in range(15):
                for y in range(15):
                    row=[square(x+dx*t,y+dy*t) for t in range(-2,n+2)]
                    if not all(row[2:-2]):continue
                    mask=sum(row[2:-2]);adj=row[1]|row[-2]
                    for bit in row[2:-2]:
                        i=bit.bit_length()-1
                        if n==5:five[i].append((mask,adj))
                        elif row[1] and row[-2]:
                            four[i].append((mask,adj,row[0]|row[-1],axis))
    return five,four
FIVE,FOUR=lines()
def oracle(p):
    B=sum(1<<i for i in p[::2])
    W=sum(1<<i for i in p[1::2])
    empty=sorted(set(range(225))-set(p))
    old=0;gain={}
    for b in empty:
        bbit=1<<b; added=W|bbit; gain[b]=0
        for seg,_ in FIVE[b]:
            if B&seg:continue
            left=seg&~added
            if left==0: old|=bbit
            elif left.bit_count()==1: gain[b]|=left
    rows=[]
    for b in empty:
        bbit=1<<b;added=B|bbit
        flags=ends=threes=pairs=0
        groups=set()
        for seg,adj in FIVE[b]:
            if W&seg:continue
            own=seg&added
            if own==seg:flags|=1 if adj&added else 16
            if adj&added:continue
            if own.bit_count()==4:groups.add(own);ends|=seg^own
            if own.bit_count()==3:threes+=1
            if own.bit_count()==2:pairs+=1
        open3=len({axis for seg,adj,out,axis in FOUR[b]
                   if (seg&added).bit_count()==3 and not (W&seg or (W|added)&adj or added&out)})
        block=counter=-1
        if ends.bit_count()==1:
            block=ends.bit_length()-1
            # A new Black stone can remove the White target at b, and cannot
            # remove an immediate White win anywhere else.
            counter=((old|gain[block])&~(ends|bbit)).bit_count()
        white=(old&~bbit).bit_count()
        cover=bool(old&bbit)
        if cover:flags|=8
        if len(groups)>=2:flags|=2
        if open3>=2:flags|=4
        prevent=gain[b].bit_count()
        tier=1
        if cover or open3 or prevent>=2 or threes>=2:tier=2
        if ends:tier=3
        if ends.bit_count()>=2:tier=4
        if white or flags&7:tier=0
        if flags&16:tier=5
        score=(1048576*tier+300000 + 90000*cover+27000*open3+2800*threes+480*pairs+
               3600*prevent-64000*min(2,max(0,counter))-24000*bool(white)
               -16000*bool(flags&4)-30000*bool(flags&3))
        rows.append(Move(b,score,tier,ends.bit_count(),block,counter,white,len(groups),
                         open3,threes,pairs,prevent,flags))
    return sorted(rows,key=lambda m:(-m.score,m.b))

def fixture(B,W):
    if len(B)!=len(W):raise ValueError()
    return bytes(v for pair in zip(B,W) for v in pair)
def controls(r):
    cases=[
        (fixture([110,111,113,114],[6,7,8,9]),112,dict(tier=5,white=2)),
        (fixture([109,110,111,113,114],[15,61,33,3,45]),112,dict(tier=0,flags=1)),
        (fixture([109,110,111,113,114,82,97,127,142],[15,61,33,3,45,123,8,210,69]),112,dict(tier=5,flags=17)),
        (fixture([109,110,111],[4,6,8]),112,dict(tier=4,ends=2,fours=1)),
        (fixture([0,1,2],[91,153,95]),3,dict(tier=3,block=4,counter=0)),
        (fixture([110,111,113],[108,109,24]),112,dict(tier=3,block=114)),
        (fixture([110,111,113],[109,99,84]),112,dict(tier=3,block=114,counter=0)),
        (fixture([110,111,113,219],[109,99,84,69]),112,dict(tier=3,block=114,counter=2)),
        (fixture([110,111,97,127,142,113],[1,66,44,69,9,204]),112,dict(tier=0,fours=2,flags=2)),
        (fixture([110,111,97,127],[1,66,44,69]),112,dict(tier=0,open3=2,flags=4)),
        (fixture([2,18,51,65],[105,106,107,108]),109,dict(tier=2,white=0,flags=8)),
        (fixture([0,16,32],[7,81,204]),48,dict(block=64,counter=0)),
        (fixture([14,28,42],[7,81,204]),56,dict(block=70,counter=0))]
    for (p,b,fields),row in zip(cases,r.rank([z[0] for z in cases],225)):
        m=next(m for m in row if m.b==b)
        for key,want in fields.items():
            if getattr(m,key)!=want:raise AssertionError((p.hex(),m,key,want))
        if row!=oracle(p):raise AssertionError(('oracle',p.hex()))
    if r.rank([])!=[]:raise AssertionError('empty input')
    for p,k in [(b'x',8),(b'xx',8),(b'\x00\xe1',8),(b'',0),(b'',226)]:
        try:r.rank([p],k)
        except ValueError:continue
        raise AssertionError(('invalid guard',p,k))
    return len(cases)
def timings(r,paths,n):
    data=pack(paths)
    out={}
    for label,fn in (('packed',lambda:r.raw(data,12)),('top',lambda:r.top(paths,12)),
                     ('full',lambda:r.rank(paths,12))):
        fn()
        dt=[]
        for _ in range(n):
            t=time.perf_counter_ns();res=fn();dt.append(time.perf_counter_ns()-t)
            if not res:raise AssertionError()
        out[label]=round(statistics.median(dt)/1000/len(paths),3)
    return out

def run(args):
    if args.refresh:
        (HERE/'examples74.json').write_text(json.dumps(sample(args.refresh),indent=1)+'\n')
    paths=[bytes.fromhex(h) for h in json.loads((HERE/'examples74.json').read_bytes())]
    rng=random.Random(7408)
    randoms=[bytes(rng.sample(range(225),rng.randrange(20,33,2))) for _ in range(args.random)]
    edge=[bytes(rng.sample(range(225),d)) for d in (0,2,10,40,60,88,120,152,196,224)]
    allp=paths+randoms+edge
    rankers=[Ranker()]
    if args.cuda:rankers.append(Ranker('cuda'))
    test=dict(real=len(paths),random=len(randoms),edge=len(edge),by_length=Counter(map(len,paths)))
    for r in rankers:test['controls']=controls(r)
    actual=rankers[0].rank(allp,225)
    test['checked_moves']=sum(map(len,actual))
    test['first_real']=Counter(row[0].tier for row in actual[:len(paths)])
    test['rank_first_real']=sum(any(m.rank_first for m in row) for row in actual[:len(paths)])
    for p,obs in zip(allp,actual):
        ref=oracle(p)
        if obs!=ref:
            mismatch=next(((i,x,y) for i,(x,y) in enumerate(zip(obs,ref)) if x!=y),None)
            raise AssertionError((p.hex(),len(obs),len(ref),mismatch))
    data=pack(allp)
    for k in [1,7,12,32,128,225]:
        cpu=rankers[0].raw(data,k)
        for r in rankers:
            gpu=r.raw(data,k)
            if cpu!=gpu:
                i=next(i for i in range(len(cpu)) if cpu[i]!=gpu[i])
                raise AssertionError((k,allp[i//(16*k)].hex(),i%(16*k),cpu[i],gpu[i]))
            raw=r.top(allp,k)
            if raw!=[bytes(m.b for m in row[:k]) for row in actual]:
                raise AssertionError(('order',k))
    test['sha256']=hashlib.sha256(cpu).hexdigest()
    print('verified',test,flush=True)
    for r in rankers:
        speed={}
        for n in args.sizes:
            jobs=(paths*((n+len(paths)-1)//len(paths)))[:n]
            speed[n]=timings(r,jobs,args.reps)
            print(r.backend,n,speed[n],'us/board',flush=True)
        test[r.backend+'_us']=speed
        r.close()
    if args.output:args.output.write_text(json.dumps(test,indent=2)+'\n')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cuda',action='store_true',help='also verify CUDA output byte for byte')
    parser.add_argument('--random',type=int,default=128)
    parser.add_argument('--sizes',nargs='+',type=int,default=[1,54,206,1024])
    parser.add_argument('--reps',type=int,default=7)
    parser.add_argument('--refresh',type=Path,help='rebuild fixture from q000..008')
    parser.add_argument('--output',type=Path)
    run(parser.parse_args())
