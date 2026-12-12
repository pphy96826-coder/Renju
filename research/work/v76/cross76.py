"""Full second review of every tactical strategy using sets, without native code."""
from verify76 import _digest
from verify76 import *
from kill import setcheck
from reference import judge
def tables():
    pairs=[]
    for dx,dy in [(1,0),(0,1),(1,1),(-1,1)]:
        allowed=before=after=0
        for i in range(225):
            x,y=i%15,i//15
            if not (0<=x+4*dx<15 and 0<=y+4*dy<15):continue
            allowed|=1<<i
            if 0<=x-dx<15 and 0<=y-dy<15:before|=1<<i
            if 0<=x+5*dx<15 and 0<=y+5*dy<15:after|=1<<i
        pairs.append((dx+15*dy,allowed,before,after))
    return pairs
LINES=tables()
def runends(B,W,black=True):
    # Align five possible start-cell sets. A missing endpoint can be filled
    # when the other four bits are present, with both outside bits clear for Black.
    result=0
    for d,m,pre,post in LINES:
        if black:m&=~(((B<<d)&pre)|((B>>(5*d))&post))
        a=B>>d;b=a>>d;c=b>>d;e=c>>d
        head=B&a&m;tail=c&e&m
        result|=(a&b&tail)|((B&b&tail)<<d)|((head&tail)<<(2*d))|((head&b&e)<<(3*d))|((head&b&c)<<(4*d))
    return result&~(B|W)&ALL
def cross(leaf):
    h,t=leaf
    q=bytes.fromhex(h)
    v=dict(p=h,b=t[-1][0],d=t[-1][1],nodes=t,format=FORMAT)
    v['sha256']=_digest(v)
    z=setcheck.check(q,v)
    return z['nodes'],z['white'],z['passes']
def run(n):
    import random
    rng=random.Random(7611)
    for i in range(2000):
        B=rng.getrandbits(225);W=rng.getrandbits(225)&~B
        for side in (True,False):need(completions(B,W,side)==runends(B,W,side),'line geometry')
    setcheck.completions=runends
    raw=(DATA/'proof76.json.gz').read_bytes()
    report=json.loads((DATA/'verified.json').read_bytes())
    need(report['sha256']==hashlib.sha256(raw).hexdigest(),'different proof')
    leaves=[(h,t)for h,t,_ in json.loads(gzip.decompress(raw))['proofs']if t]
    rng.shuffle(leaves);start=time.monotonic();counts=[0]*3
    with mp.get_context('fork').Pool(n)as pool:
        for i,stats in enumerate(pool.imap_unordered(cross,leaves,chunksize=3),1):
            for j,x in enumerate(stats):counts[j]+=x
            if i%2000==0:print(i,counts[0],round(time.monotonic()-start,2),flush=True)
    need(counts==[report[x]for x in ('nodes','white_with_pass','passes')],'replay counts')
    out=dict(sha256=report['sha256'],sets=4000,verified=len(leaves),nodes=counts[0],white_with_pass=counts[1],passes=counts[2])
    print('PASS',out,round(time.monotonic()-start,2))
    (DATA/'cross.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':run(int(sys.argv[1]) if len(sys.argv)>1 else 4)
