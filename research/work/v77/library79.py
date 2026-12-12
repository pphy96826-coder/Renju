from allsource79 import *
from checklocks import guard,must
from functools import lru_cache
import gc
OLD=DATA/'improved78'
OUT79=DATA/'multiple79'
WORK=DATA/'plan79'
key=tr.reader.key
def profiles(where=OLD):
    s=readfile(where/'summary.json')
    require(s['reviewed']==27,'incomplete')
    return {name(w):readfile(where/('H8-'+name(w)+'-I7.routes.json'))['routes']for w in sorted(pt(x)for x in s['roots'])}
def unresolved(where=OLD):
    return {bytes.fromhex(r['q']):[bytes.fromhex(g['q'])for g in r['gaps']] for routes in profiles(where).values() for r in routes.values()if r['gaps']}
def lookup(q):
    return bytes(sorted(q[4::2])+sorted(q[3::2]))
def load():
    idx=defaultdict(list)
    m=readfile(INDEX/'manifest.json')
    require(m['snapshot']==snapshot()[0]and len(m['counts'])==8,'incorrect index')
    gc.disable()
    for a in m['files']:
        with (INDEX/(a+'.bin')).open('rb')as f:
            while True:
                try:q,t=marshal.load(f)
                except EOFError:break
                # Store rows in native coordinates, lookup via all inverse transforms.
                idx[lookup(q)].append((q,marshal.dumps(t,2)if type(t)is list else t))
    print('index',len(idx),'keys',flush=True)
    gc.freeze()
    return dict(idx)
def options(idx,q):
    # Exact board first. Then one change of a White stone and finally
    # one extra change to Black 3. Revalidate on the physical position.
    rows=[]
    for k,inv in enumerate(tr.INV):
        v=q.translate(inv);w=v[1::2];b=v[::2]
        for src,packed in idx.get(lookup(v),()):
            exactB=v[2]==src[2]
            exactW=v[1]==src[1]
            score=2*int(not exactB)+int(not exactW)
            rows.append((score,k,src,packed))
    seen=set()
    for score,k,src,packed in sorted(rows,key=lambda r:r[0]):
        if type(packed)is int:
            choice=tr.D4[k][packed]
            sig=(choice,src[1],k)
        else:
            choice=tr.turn(marshal.loads(packed),k)
            sig=(packed,src[1],k)
        if sig in seen:continue
        seen.add(sig)
        yield name(src[1]),k,score,choice
def enroll(q):
    hits=Counter();passed=Counter();bs=Counter();line=[]
    for src,k,d,t in options(db,q):
        hits[src]+=1
        b=t if type(t)is int else t[-1][0]
        if b in q:continue
        tag='%s-d4-%d-%d'%(src,k,d)
        bs[b]+=1 if d>1 else 3
        if type(t)is int:
            line.append((b,tag))
            continue
        if not guard(q,t):continue
        try:tr.replay(q,t)
        except ValueError:continue
        passed[src]+=1
        line.append((t,tag))
    return q,hits,passed,bs,line
def launch():
    global db
    WORK.mkdir(exist_ok=True)
    db=load()
    missing=unresolved()
    targets={q for q in missing}
    for leaves in missing.values():targets.update(leaves)
    print(len(missing),'target white4',len(targets),'queries',flush=True)
    count=Counter();passages=Counter();good={};hints={};allhits={}
    with mp.get_context('fork').Pool(85)as pool:
        for q,h,p,bs,rows in pool.imap_unordered(enroll,sorted(targets),chunksize=3):
            count.update(h);passages.update(p)
            hints[q.hex()]=[[b,v]for b,v in bs.most_common()]
            allhits[q.hex()]=dict(h)
            tt=[x for x in rows if type(x[0])is list]
            if tt:good[q.hex()]=min(tt,key=lambda x:x[0][-1][1])
    tr.write(WORK/'library.json.gz',dict(tactics=good,ratings=hints,counts=count,verified=passages,hits=allhits))
    print(len(good),count,passages,flush=True)
if __name__=='__main__':launch()
