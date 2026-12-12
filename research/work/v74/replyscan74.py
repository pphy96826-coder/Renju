"""Batched 2-ply geometric stress test for setup proposals. Not a referee."""
import os,ctypes as C,sys,atexit,time,statistics,json,multiprocessing as mp
from contextlib import suppress
from pathlib import Path
from tactical74 import Ranker
from array import array
HERE=Path(__file__).resolve().parent
class Scan:
    def __init__(self):
        if not os.environ.get('CUDA_VISIBLE_DEVICES'):os.environ['CUDA_VISIBLE_DEVICES']='2'
        self.lib=lib=C.CDLL(str(HERE/'libreplyscan74.so'))
        lib.new74.restype=C.c_void_p
        lib.delete74.argtypes=[C.c_void_p]
        lib.scan74.argtypes=[C.c_void_p,C.c_char_p,C.c_int,C.c_void_p]
        lib.scan74.restype=C.c_char_p
        self.ctx=lib.new74()
    def close(self):
        if self.ctx:self.lib.delete74(self.ctx);self.ctx=None
    def __call__(self,setups):
        n=len(setups)
        if not 1<=n<=65536:raise ValueError('batch')
        data=bytearray()
        for a in setups:
            if not len(a)%2 or len(set(a))!=len(a) or max(a)>=225:raise ValueError('bad prefix')
            board=bytearray(225)
            for i,b in enumerate(a):board[b]=1+i%2
            data.extend(board)
        out=array('i',[0])*(n*225)
        assert out.itemsize==4
        err=self.lib.scan74(self.ctx,bytes(data),n,out.buffer_info()[0])
        if err:raise RuntimeError(err.decode())
        return out
def order(engine,ranker,paths,history):
    t=time.monotonic()
    setups=[];keys=[];out=[[] for p in paths]
    for i,(p,moves,blocked) in enumerate(zip(paths,ranker.rank(paths,32),history)):
        for m in moves:
            if m.b in blocked or not m.tier or m.white:continue
            setups.append(p+bytes([m.b]))
            keys.append((i,m))
    if not setups:return out,0,0,0
    values=engine(setups);pairs=0
    for j,(i,m) in enumerate(keys):
        row=[x for x in values[225*j:225*j+225] if x>=0]
        pairs+=len(row)
        # Worst few replies dominate. Average breaks ties and weak tactical
        # signals may rearrange the queue but never remove any White reply.
        small=sorted(row)[:8]
        prior=(m.score+2*small[0]+sum(small)/8+sum(row)/len(row))
        out[i].append((round(prior),m.b))
    out=[[b for v,b in sorted(items,reverse=True)[:12]] for items in out]
    return out,len(keys),pairs,round(1000*(time.monotonic()-t),3)
def serve(pipe):
    s=Scan()
    try:
        with Ranker('cuda') as ranker:
            while True:
                msg=pipe.recv()
                if msg is None:break
                pipe.send(order(s,ranker,*msg))
    finally:s.close()
service=None
def finish():
    global service
    if service:
        proc,c=service
        with suppress(Exception):c.send(None)
        proc.join(3)
        if proc.is_alive():proc.terminate();proc.join(3)
        c.close();service=None
atexit.register(finish)
def candidates(paths,history,i):
    global service
    if not paths:return {}
    try:
        if service is None:
            c,b=mp.get_context('fork').Pipe()
            proc=mp.get_context('fork').Process(target=serve,args=(b,),daemon=True)
            proc.start();b.close();service=(proc,c)
        proc,c=service
        c.send((paths,history))
        if not c.poll(12):raise TimeoutError('scan')
        rows,n,pairs,ms=c.recv()
        if len(paths)!=len(rows):raise ValueError('shape mismatch')
        print('REPLY_GPU',i,len(paths),n,pairs,ms,flush=True)
        return dict(zip(paths,rows))
    except Exception as e:
        print('REPLY_FALLBACK',repr(e),flush=True);finish();return {}
if __name__=='__main__':
    s=Scan()
    pp=[bytes.fromhex(h) for h in json.loads(Path(sys.argv[1]).read_text())['survey']]
    with Ranker('cuda') as gpu,Ranker('cpu') as cpu:
        sets=[p+bytes([z.b]) for p,r in zip(pp,cpu.rank(pp,6)) for z in r][:48]
        ref=s(sets);qs=[];ids=[]
        for i,a in enumerate(sets):
            for w in range(225):
                if w in a:
                    assert ref[225*i+w]==-1
                else:
                    ids.append(225*i+w);qs.append(a+bytes([w]))
        rows=cpu.rank(qs,1)
        assert ids and all(ref[j]==r[0].score for j,r in zip(ids,rows))
        result=order(s,gpu,pp,[set() for _ in pp])
        print(json.dumps(dict(setups=len(sets),verified=len(ids),paths=len(pp),
           candidates=result[1],responses=result[2],elapsed_ms=result[3])))
    s.close()
