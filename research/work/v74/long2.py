"""Second pass at frequently shared Black moves, below the v67 publication frontier."""
from drive74 import *
import reconsider74 as parent
from project74 import init_projector
from collections import Counter
import project74
root=D74/'deep2'
parent.root=root
def candidates(case):
    p,choices=case
    return parent.candidates((p,None,choices))
def run():
    f,qs=baseline();root.mkdir(exist_ok=True)
    pinned=V.proof_pins(True)
    current=read(D74/'q109.json')
    first={'706162537e8c6f71':[110,96,129,156,84],
        '706162546f717e607f81':[140],
        '706162546f717e5181525055538c7f806c6e8f9f':[],
        '70607e7f8c629aa86e5f5e8e':[],
        '70607e7f8c9a62548e9e':[],
        '70607e7f8c9a62548f80':[]}
    voting=defaultdict(Counter)
    for i in range(86,110):
        q=read(D74/('q%03d.json'%i))
        for h,paths in q['frontier'].items():
            if len(h)%4 or h not in current['frontier']:continue
            for x in paths:
                for n in range(len(h)+4,min(41,len(x)),4):
                    if x.startswith(h):voting[h][x[:n]]+=1
    for depth in range(2):
        for h,counts in voting.items():
            if not counts:continue
            for key,n in counts.most_common():
                p=bytes.fromhex(key)
                if key in first or board(p) in pinned or tactic.block(p) is not None:continue
                if depth and n<40:break
                first[key]=[];break
    seen=set();tasks=[]
    for h,moves in first.items():
        p=bytes.fromhex(h)
        if rt(p) in seen or board(p) in pinned or tactic.block(p) is not None:continue
        tasks.append((p,moves));seen.add(rt(p))
    print('CASES',len(tasks),flush=True)
    manifest=root/'manifest.json'
    with mp.get_context('fork').Pool(16,initializer=init_projector) as pool:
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
            print('LONG2',r['p'],[(o['b'],round(o['floor'],5),o['length']) for o in r['opts']],flush=True)
            finished.append(r)
            atomic(root/'scores.json',dict(profile=ident8(),ms=parent.ms,rows=finished))
if __name__=='__main__':run()
