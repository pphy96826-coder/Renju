"""One GPU process. Its only output is a move-order hint, never a win or a cutoff."""
from drive74 import *
import atexit,traceback
service=None
def compute(pipe):
    if not os.environ.get('CUDA_VISIBLE_DEVICES'):os.environ['CUDA_VISIBLE_DEVICES']='2'
    from tactical74 import Ranker
    with Ranker('cuda') as engine:
        while True:
            paths=pipe.recv()
            if paths is None:break
            start=time.monotonic()
            rows=engine.rank(paths,8)
            pipe.send(([[[m.b,m.tier,m.counter,m.score] for m in row] for row in rows],round(1000*(time.monotonic()-start),3)))
def stop():
    global service
    if service:
        p,pipe=service
        with suppress(Exception):pipe.send(None)
        p.join(2)
        if p.is_alive():p.terminate()
        pipe.close();service=None
atexit.register(stop)
def rank(paths):
    global service
    if not paths:return {}
    try:
        if not service:
            rx,sx=mp.get_context('fork').Pipe()
            p=mp.get_context('fork').Process(target=compute,args=(sx,),daemon=True)
            p.start();sx.close();service=(p,rx)
        proc,rx=service
        rx.send(paths)
        if not rx.poll(15):raise TimeoutError('GPU')
        rows,elapsed=rx.recv()
        print('CUDA',len(paths),elapsed,flush=True)
        return {rt(q):row for q,row in zip(paths,rows)}
    except Exception as error:
        print('CUDA_SKIPPED',repr(error),flush=True);stop();return {}
