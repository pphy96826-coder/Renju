"""Second pass at frequently shared Black moves, below the v67 publication frontier."""
from drive74 import *
import reconsider74 as parent
from project74 import init_projector
from collections import Counter
import project74
root=D74/'deep13'
parent.root=root
def candidates(case):
    p,choices=case
    return parent.candidates((p,None,choices))
def run():
    f,qs=baseline();root.mkdir(exist_ok=True)
    pinned=V.proof_pins(True)
    first={"7061627e5471515346384563557343444226":[23],"7061627e5471515346384563557343444283":[147],"7061627e547151534638456355738335444333364847":[52,55,66],"7061627e5471515346384563557383354443333648473424":[55],"7061627e5471515346384563557383354443333648473764":[],"7061627e5471515346384563557383354443333648473728":[],"7061627e547151534638456355738335444333364243":[]}
    seen=set();tasks=[]
    for h,moves in first.items():
        p=bytes.fromhex(h)
        if len(p)%2 or len(p)!=len(set(p)) or max(p)>=225 or rt(p) in seen or board(p) in pinned or tactic.block(p) is not None:continue
        tasks.append((p,moves));seen.add(rt(p))
    print('CASES',len(tasks),flush=True)
    manifest=root/'manifest.json'
    with mp.get_context('fork').Pool(12,initializer=init_projector) as pool:
        if manifest.exists():data=read(manifest)
        else:data=pool.map(candidates,tasks);atomic(manifest,data)
        finished=[]
        for r in data:
            p=bytes.fromhex(r['p'])
            todo=set(p+bytes([o['b'],w]) for o in r['opts'] for w in o['ws'])
            out={z['p']:z['move'] for z in pool.imap_unordered(parent.evaluate,sorted(todo)) if z}
            for o in r['opts']:
                ws=o['ws'];a=p+bytes([o['b']]);z=[out.get((a+bytes([w])).hex()) for w in ws]
                if not all(z):continue
                o.update(scores=z,floor=min(x['rate'] for x in z),length=sum(score(x) for x in z)/8)
            r['opts']=sorted([o for o in r['opts'] if 'floor' in o],key=lambda z:(-z['floor'],z['length']))
            print('LONG13',r['p'],[(o['b'],round(o['floor'],5),o['length']) for o in r['opts']],flush=True)
            finished.append(r)
            atomic(root/'scores.json',dict(profile=ident8(),ms=parent.ms,rows=finished))
if __name__=='__main__':run()
