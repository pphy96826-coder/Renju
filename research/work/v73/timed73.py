"""Paired first emitted +M, proof computation and ready-to-store compact leaf, one thread."""
import short70 as short
from seal73 import checked
from pathlib import Path
import json,time,sys,multiprocessing as mp,random,re,hashlib,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'solver-v70/src'))
from recover70 import V,safe70,require
clock=time.perf_counter_ns
EXE=V.BINDIR/'pbrain-rapfi'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def native(engine,p,ms):
    legal=[m for m in range(225) if m not in p and V.in_area(m,p)]
    oldsend,oldread=engine.send,engine.read
    log=[];sendtime=0
    def send(msg):
        nonlocal sendtime
        if msg.startswith('YXNBEST'):sendtime=clock()
        oldsend(msg)
    def read(f,sec):
        def record(s):
            if sendtime:log.append((clock(),s))
            return f(s)
        return oldread(record,sec)
    start=clock()
    engine.send=send;engine.read=read
    try:
        z=engine.query(p,1,ms=ms,max_node=3000000,allowed=legal,reuse_tt=False)
        elapsed=clock()-start
    finally:engine.send=oldsend;engine.read=oldread
    require(sendtime and z and not engine.last_warm,'no analysis')
    reports=[]
    for tick,line in log:
        m=re.search(r'\bEval \+M(\d+)\b',line) or re.search(r'^MESSAGE \(1\) \+M(\d+) ',line)
        if not m:continue
        timing=re.search(r'\bTime ([^| ]+)',line)
        reports.append(dict(d=int(m.group(1)),wall=round((tick-start)/1000),stream=round((tick-sendtime)/1000),
                            engine=timing.group(1) if timing else None,raw=line))
    return dict(wall=round(elapsed/1000),start=round((sendtime-start)/1000),final=z[0],
          first=reports[0] if reports else None,short=next((r for r in reports if r['d']<=min(10,35-len(p))),None))
def single(p):
    start=clock();z=checked(p,mode=2,budget=100000)
    marker=z.pop('token',None)
    wall=round((clock()-start)/1000)
    z.pop('proof',None)
    return dict(result=z,leaf=marker,wall=wall)
def init():
    global engine
    from multiprocessing.util import Finalize
    engine=V.Deep(EXE);engine.game_ply_cap=35
    Finalize(None,engine.close,exitpriority=10)
    native(engine,bytes([112,97,98,96]),110)
def one(task):
    i,seq,ms=task
    p=bytes.fromhex(seq)
    if i%2:rap=native(engine,p,ms)
    shortdata=single(p)
    if not i%2:rap=native(engine,p,ms)
    return dict(i=i,p=seq,rapfi=rap,short=shortdata)
if __name__=='__main__':
    safe70()
    source=HERE/(sys.argv[5] if len(sys.argv)>5 else 'sample70.json');rows=json.loads(source.read_bytes())
    ms=int(sys.argv[1]);workers=int(sys.argv[2]);seed=int(sys.argv[3]);name=sys.argv[4]
    todo=list(enumerate(rows));random.Random(seed).shuffle(todo)
    results=[];t=time.monotonic()
    with mp.get_context('fork').Pool(workers,initializer=init) as pool:
        for row in pool.imap_unordered(one,[(i,r['p'],ms) for i,r in todo]):
            results.append(row)
            if len(results)%25==0:
                print(len(results),round(time.monotonic()-t,2),flush=True);safe70()
    results.sort(key=lambda d:d['i'])
    require([z['p'] for z in results]==[r['p'] for r in rows],'wrong sample')
    doc=dict(ms=ms,workers=workers,seed=seed,sample=digest(source),driver=digest(Path(V.__file__)),
             engine=digest(EXE),version=short.VERSION,results=results)
    (HERE.parent/(name+'.json')).write_bytes(short.encoded(doc))
    print('DONE',len(results),round(time.monotonic()-t,3))
