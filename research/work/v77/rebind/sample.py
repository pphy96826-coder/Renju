"""E11 short strategy transfer to other White-2 representatives. Local sample only."""
import json, gzip, hashlib, sys, time, multiprocessing as mp, statistics
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
sys.path[:0]=[str(WORK/'v75'),str(WORK/'v76')]
from kill.api import verify,_digest,FORMAT
from fast import search
MATRIX=WORK/'v76/results/matrix.json.gz'
def coord(x):return chr(65+x%15)+str(15-x//15)
def key(v):return hashlib.sha256(b'77-rebind-v1'+bytes(v[:3])).digest()
def play(q,t):
    item=dict(format=FORMAT,p=q.hex(),b=t[-1][0],d=t[-1][1],nodes=t)
    item['sha256']=_digest(item)
    return verify(q,item,19)
def measure(task):
    i,w=task
    x,b,y,t,c=sample[i]
    if w in (x,y):return [w,i,'occupied',0,None,None,0]
    q=bytes([112,w,128,x,b,y])
    t0=time.process_time_ns()
    try:
        play(q,t);flag='win'
    except ValueError as e:
        if str(e)!='strategy rejected by full replay':raise
        flag=diagnose(q,t)
    dt=(time.process_time_ns()-t0)//1000
    if w==64:
        assert flag=='win'
        return [w,i,flag,dt,None,None,t[-1][1]]
    t0=time.process_time_ns()
    z=search(q,17,58000,strategy=9)
    if z['status']!='WIN':
        z=search(q,19,260000,strategy=12)
    scan=(time.process_time_ns()-t0)//1000
    return [w,i,flag,dt,z['status']=='WIN',scan,t[-1][1]]
def diagnose(q,t):
    w=q[1]
    if t[-1][0]==w:return 'first_black_taken'
    if any(v[0]==w for v in t):return 'black_point_in_template'
    if any(v[2]==w for v in t):return 'forced_block_in_template'
    if any(v[2]==-3 and w in v[4::2]for v in t):return 'exception_in_template'
    return 'other_replay_failure'
def summarize(rows):
    tested=[v for v in rows if v[2]!='occupied']
    hits=[v for v in tested if v[2]=='win']
    rejects=[v for v in tested if v[2]!='win']
    t=sum(v[3] for v in tested)
    f=sum(v[5] or 0 for v in tested)
    return dict(n=len(rows),tested=len(tested),matched=len(hits),rejected=len(rejects),replay_us=t,
        fresh_us=f, fresh_hits=sum(bool(v[4]) for v in tested),
        fresh_only=sum(bool(v[4]) for v in rejects), union=len(hits)+sum(bool(v[4]) for v in rejects),
        replay_then_fresh_us=t+sum(v[5] or 0 for v in rejects),
        counts=dict(Counter(v[2]for v in rows)))
if __name__=='__main__':
    n=int(sys.argv[1])if len(sys.argv)>1 else 192
    workers=int(sys.argv[2])if len(sys.argv)>2 else 6
    data=MATRIX.read_bytes()
    sample=sorted((r for r in json.loads(gzip.decompress(data)) if r[3]),key=key)[:n]
    reps=[112-15*k-j for k in range(1,8) for j in range(k+1)]
    assert len(reps)==35
    active=[w for w in reps if coord(w)not in ('H9','G9')]
    start=time.monotonic()
    with mp.get_context('fork').Pool(workers) as pool:
        out=[]
        for row in pool.imap_unordered(measure,((i,w) for i in range(n)for w in active),chunksize=3):
            out.append(row)
            if len(out)%1000==0:print(len(out),time.monotonic()-start,flush=True)
    result=dict(matrix=hashlib.sha256(data).hexdigest(),control='E11',skipped=['H9','G9'],n=n,workers=workers,
                elapsed=time.monotonic()-start,
                total=summarize([v for v in out if v[0]!=64]),
                openings={coord(w):summarize([v for v in out if v[0]==w])for w in active})
    print(result['total'])
    (HERE/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    (HERE/'observations.json.gz').write_bytes(gzip.compress(json.dumps(dict(samples=[v[:3]for v in sample],rows=sorted(out))).encode(),mtime=0))
