"""Probe new white-2/4 positions. Keep a separate frontier of tested opening moves."""
from expand49 import *
import tempfile
def try_black(job):
    p,ms=job
    require(live8(),'stopped')
    with tempfile.TemporaryDirectory(dir=J8) as folder:
        r=Batch8();b=RecoveryNative(Path(folder)/'tape');b.e.game_ply_cap=35
        try:
            rows,_=b.step(p,ms,3)
            opts=[x['move'] for x in rows];pin=r.pins.get(board(p))
            if pin:opts=[pin[0]]
            picked=[]
            for move in opts:
                if move in p or not V.in_area(move,p) or not check_action(r.r,p,move):continue
                old=progress.get(p[:2].hex(),{}).get(board(p+bytes([move])).hex(),[])
                ws,method=r.rank(p,move,old)
                if len(ws)==8:
                    picked.append(dict(p=p.hex(),b=move,ord=ws,method=method,tail=False,leaves={}))
                    if len(p)==4:break
            print(seq(p),[(co(x['b']),seq(x['ord'])) for x in picked],flush=True)
            return dict(path=seq(p),candidates=picked,rows=rows)
        finally:b.close();r.close()
def probe():
    global progress
    m,_=guard8();scope8=start8();progress={}
    for h in ROOTS:progress[h]=read(MAIN/(h+'-progress.json'))['ranks']
    fn=J8/'openings.json';require(not fn.exists(),'duplicate')
    old=[r for r in read(J8/'pilot.json')['rows'] if len(r['p'])==4]
    with mp.get_context('fork').Pool(6,maxtasksperchild=6) as pool:
        fresh=pool.map(try_black,[(V.H+bytes([a]),4300) for a in scope8['order'][4:]])
        require(all(x['candidates'] for x in fresh),'missing opening')
        roots=old+[x['candidates'][0] for x in fresh]
        targets=[bytes.fromhex(r['p'])+bytes([r['b'],w]) for i,r in enumerate(roots) for w in r['ord'][4 if i<4 else 0:]]
        require(len(targets)==len(set(targets))==48,'count')
        atomic(J8/'top.json',dict(profile=scope8['id'],roots=roots,probes=fresh))
        probes=pool.map(try_black,[(p,1550) for p in targets],chunksize=1)
    atomic(fn,dict(profile=scope8['id'],targets=probes))
    print('DEPTH4',len(probes),sum(bool(d['candidates']) for d in probes),flush=True)
if __name__=='__main__':probe()
