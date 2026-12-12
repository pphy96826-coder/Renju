"""Long-budget checks of earlier decisions on repeatedly stalled routes. No proof publication."""
from drive74 import *
import project74
from project74 import init_projector
root=D74/'long'
ms=5100
def evaluate(p):
    require(live74(),'stop')
    dest=root/(p.hex()+'.json')
    if dest.exists():return read(dest)
    u=project74.verifier
    rows=measure(u,p,ms)
    if not rows or rows[0]['rate'] is None:return None
    info=dict(p=p.hex(),move=rows[0])
    atomic(dest,info);return info
def candidates(case):
    p,old,force=case;u=project74.verifier
    require(board(p) not in u.pins,'locked')
    choices=measure(u,p,9500,k=6)
    moves=list(dict.fromkeys(([old] if old is not None else [])+force+[r['move'] for r in choices if r.get('rate') is not None and r['rate']>=.5]))
    result=[]
    for b in moves[:5]:
        if b in p or not V.in_area(b,p) or not check_action(u.r,p,b):continue
        ws=u.rank8(p,b)
        if len(ws)!=8:continue
        result.append(dict(b=b,ws=ws))
    print('PROBE',seq(p),[(r['move'],r['eval']) for r in choices],flush=True)
    return dict(p=p.hex(),old=old,opts=result,predictions=choices)
def run():
    f,qs=baseline()
    old={x['path']:x['b'] for x in read(DEST/'edges.json')['open']}
    base='70607e627d716e5f616f8f8d'
    current=read(max(D74.glob('q???.json')))
    needed=[h for h in current['frontier'] if len(h)%4==0]
    keys=[base[:n] for n in (12,16,20,24)]+[base+'7c7f7b7a',base+'7c7f7a7b']+['706162546f71','706162546f717e51','706162546f717e518152','706162546f717e5181525055','7061627e5471']
    keys.extend(h for h in needed if len(h)<=16 and h not in keys)
    tasks=[];pins=V.proof_pins(True)
    for h in keys:
        p=bytes.fromhex(h)
        if board(p) in pins or tactic.block(p) is not None:continue
        if not any(h.startswith(n) or n.startswith(h) for n in needed):continue
        tasks.append((p,old.get(h),[155,99] if len(p)==16 and h.startswith(base) else []))
    root.mkdir(exist_ok=True)
    manifest=root/'manifest.json'
    with mp.get_context('fork').Pool(14,initializer=init_projector) as pool:
        if manifest.exists():data=read(manifest)
        else:data=pool.map(candidates,tasks);atomic(manifest,data)
        finished=[]
        for r in data:
            p=bytes.fromhex(r['p'])
            todo=set(p+bytes([o['b'],w]) for o in r['opts'] for w in o['ws'])
            out={z['p']:z['move'] for z in pool.imap_unordered(evaluate,sorted(todo)) if z}
            for o in r['opts']:
                ws=o['ws'];a=p+bytes([o['b']]);z=[out.get((a+bytes([w])).hex()) for w in ws]
                if not all(z):continue
                o.update(scores=z,floor=min(x['rate'] for x in z),length=sum(score(x) for x in z)/8)
            r['opts']=sorted([o for o in r['opts'] if 'floor' in o],key=lambda z:(-z['floor'],z['length']))
            print('LONG',r['p'],r['old'],[(o['b'],round(o['floor'],5),o['length']) for o in r['opts']],flush=True)
            finished.append(r)
            atomic(root/'scores.json',dict(profile=ident8(),ms=ms,rows=finished))
if __name__=='__main__':run()
