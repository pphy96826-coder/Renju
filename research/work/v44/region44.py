"""Conservative exact finite masks for a fixed VCF attack sequence.
Precondition: a verified nonterminal, odd-length position after Black. No pass.
One bit represents one possible initial White reply. A discarded bit is unknown.
"""
from proof44 import *
FULL=(1<<225)-1
def groups(n):
    for x in range(15):
        for y in range(15):
            for dx,dy in ((0,1),(1,0),(1,1),(1,-1)):
                if 0<=x+(n-1)*dx<15 and 0<=y+(n-1)*dy<15:
                    yield tuple(x+i*dx+15*(y+i*dy) for i in range(n))
FIVE=tuple(bits(z) for z in groups(5))
SIX=tuple((bits(z),bits(z[1:-1])) for z in groups(6))
AT5=[[t for t in FIVE if t>>i&1] for i in range(225)]
AT6=[[t for t in SIX if t[0]>>i&1] for i in range(225)]
def over(B,m):return any((s&B)==s for s,_ in AT6[m])
def counter(B,W,need):
    # White has a five already (need=5), or can play a winning point (need=4).
    # Include overlines, since every White overline also contains a five.
    reject=0
    for row in FIVE:
        if row&B:continue
        n=(W&row).bit_count()
        if n>=need:return FULL
        if n==need-1:reject|=row&~W
    return reject
def distinct(rows,domain):
    # Merge the two ends of one open four and other duplicate stone sets.
    where={}
    for stones,holes in rows:where[stones]=where.get(stones,0)|(domain&~holes)
    once=twice=0
    for where_one in where.values():
        twice|=once&where_one;once|=where_one
    return twice
def possible_fouls(B,W,m,domain):
    fours=((z&B,z&~B) for z in AT5[m] if not (z&W) and (z&B).bit_count()==4)
    # Any real three must extend to four consecutive Black stones with two
    # empty ends. Ignore all recursive extension restrictions for this upper bound.
    threes=((z&B,z&~B) for z,mid in AT6[m] if not z&W and (mid&B).bit_count()==3 and (z&B)==(mid&B))
    return distinct(fours,domain)|distinct(threes,domain)
def wins(B,W):
    ends=0
    for t in FIVE:
        if t&W or (t&B).bit_count()!=4:continue
        hole=t&~B;m=hole.bit_length()-1
        if not over(B|hole,m):ends|=hole
    return ends
def family(a,attack,domain,cap=35,pins=None):
    require(len(a)%2 and len(set(a))==len(a) and max(a)<225,'invalid base')
    B=bits(a[::2]);W=bits(a[1::2])
    require(not domain&~(FULL^(B|W)),'occupied or outside')
    if not attack or len(a)+2*len(attack)>cap:return 0
    occ=list(a);n=len(a)+1
    if pins:
        for w in points(domain):
            p=pins.get(board(a+bytes([w])))
            if p and p[0]!=attack[0]:domain&=~(1<<w)
    domain&=~counter(B,W,5)
    for j,m in enumerate(attack):
        if not domain or type(m)!=int or not 0<=m<225 or not V.in_area(m,occ):return 0
        stone=1<<m
        if (B|W)&stone:return 0
        domain&=~stone;B|=stone;occ.append(m);n+=1
        if over(B,m) or n>cap:return 0
        last=j+1==len(attack)
        if any((z&B)==z for z in AT5[m]):return domain if last else 0
        domain&=~possible_fouls(B,W,m,domain)
        if not domain or n+2>cap:return 0
        domain&=~counter(B,W,4)
        ends=wins(B,W)
        if not ends:return 0
        if last:
            if ends.bit_count()<2:return 0
            return domain&~ends if ends.bit_count()==2 else domain
        # Continue only with a common, uniquely determined blocking point.
        if ends.bit_count()!=1:return 0
        domain&=~ends;W|=ends;n+=1
    return 0
def samples():
    import zlib
    db=sqlite3.connect((Y/'end-5'/'snapshot.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
    try:
        ident=sha(js(spec(4,35)).encode())
        for a,e,h,m,raw in db.execute("""select p.sample,z.exclude,z.hits,z.missing,z.lines from zone z
           join position p on p.id=z.pos where z.profile=? order by z.pos""",(ident,)):
            yield a,integer(e),integer(h),integer(m),json.loads(zlib.decompress(raw))
    finally:db.close()
def worker(inputs):
    slot,num=inputs;cnt=collections.Counter();ref=Referee();pins=V.proof_pins(True)
    try:
        for i,(a,ex,hit,gap,groups) in enumerate(samples()):
            if i%num!=slot:continue
            if not i%64:require(ok(),'STOP')
            domain=hit|gap;covered=0;req=[];passed=0;covered_long=0
            require(not hit&gap and (domain|ex)==(FULL^bits(a)) and not domain&ex,'input')
            for t,known in groups:
                # Use a necessary condition to limit generation, never approximate
                # untested White replies as successes.
                m=family(a,t,domain&~covered,35,pins)
                if not m:continue
                refmask=int(known,16)
                direct=m&refmask
                cnt['same_proof']+=direct.bit_count()
                if len(t)>=2:covered_long|=m
                cnt['groups']+=1
                # Check every extrapolated bit from scratch, plus an independent
                # sample from the matching archive to catch scope mistakes.
                test=(m&~refmask)
                if direct:test|=direct&-direct
                req.extend((a+bytes([w]),dict(lines=[list(t)])) for w in points(test))
                covered|=m
            for i0 in range(0,len(req),256):
                batch=req[i0:i0+256]
                for (q,kw),ans in zip(batch,ask_many(ref,batch),strict=True):
                    t=kw['lines'][0]
                    require(ans.get('vcf')==t and V.vcf_within(ref,q,t,35),('false positive',seq(q),t,ans))
                    passed+=1
            cnt.update(boards=1,eligible=domain.bit_count(),old=hit.bit_count(),predicted=covered.bit_count(),
                multi_attack=covered_long.bit_count(),extra=(covered&gap).bit_count(),unclassified=(domain^covered).bit_count(),
                all_covered=int(covered==domain),direct_checks=passed)
        print('FAMILY',slot,dict(cnt),flush=True)
        return cnt
    finally:ref.close()
if __name__=='__main__':
    start=time.monotonic()
    with (D/'family.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with mp.get_context('fork').Pool(3) as pool:rows=pool.map(worker,[(i,3) for i in range(3)])
        cnt=sum(rows,collections.Counter())
        require(cnt['predicted']+cnt['unclassified']==cnt['eligible'] and cnt['boards']>0,'counts')
        atomic(D/'region.json',dict(stats=dict(cnt),scope='4x35, previously checked after-black boards, extra replies only',
          source=sha(Path(__file__).read_bytes()).hex(),snapshot=sha((Y/'end-5'/'snapshot.sqlite3').read_bytes()).hex(),elapsed=round(time.monotonic()-start,3)))
        print('COMPLETE',dict(cnt))
