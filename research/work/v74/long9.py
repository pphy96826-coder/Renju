"""Second pass at frequently shared Black moves, below the v67 publication frontier."""
from drive74 import *
import reconsider74 as parent
from project74 import init_projector
from collections import Counter
import project74
root=D74/'deep9'
parent.root=root
def candidates(case):
    p,choices=case
    return parent.candidates((p,None,choices))
def run():
    f,qs=baseline();root.mkdir(exist_ok=True)
    pinned=V.proof_pins(True)
    first={"706162546f717e607f818c9a5172905f":[142],"706162546f717e5181525055538c7f808f9f6e41315e":[157],"706162546f717e5181525055538c7f808f9f":[110],"7061627151507e8c7282":[68,95],"7061627151507e8c5446728242":[],"7061627151507e8c4654":[],"7061627151507e8c72824454":[66]}
    seen=set();tasks=[]
    for h,moves in first.items():
        p=bytes.fromhex(h)
        if len(p)%2 or rt(p) in seen or board(p) in pinned or tactic.block(p) is not None:continue
        tasks.append((p,moves));seen.add(rt(p))
    print('CASES',len(tasks),flush=True)
    manifest=root/'manifest.json'
    with mp.get_context('fork').Pool(10,initializer=init_projector) as pool:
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
            print('LONG9',r['p'],[(o['b'],round(o['floor'],5),o['length']) for o in r['opts']],flush=True)
            finished.append(r)
            atomic(root/'scores.json',dict(profile=ident8(),ms=parent.ms,rows=finished))
if __name__=='__main__':run()
