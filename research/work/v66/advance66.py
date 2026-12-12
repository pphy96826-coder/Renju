"""Follow all eight White 4 after the strongest free B3 and probe the biggest improvements and every changed maximin decision."""
from maxproof66 import *
def goals():
    primary=read(HOME66/'maximin.json')['rows']
    second=read(HOME66/'nested.json')
    pp=next(g for g in second['parents'] if not g['shadow'])
    q=bytes.fromhex(pp['a'])
    main=next(x for x in primary if x['p']==q[:2].hex())
    require(not main['pinned'] and main['best']==q[2] and main['options'][0]['ws']==pp['ws'],'wrong root')
    next8=[r for r in second['rows'] if r['p'].startswith(pp['a'])]
    require([bytes.fromhex(r['p'])[-1] for r in next8]==pp['ws'],'bad path')
    def mean(r):
        return min((o for o in r['options'] if not o['shadow']),key=lambda x:(-x['mean'],-x['floor'],x['length'],x['b']))['b']
    changed=[r for r in primary if mean(r)!=r['best']]
    extra=sorted(primary,key=lambda r:-r['gain'])[:2]
    require(len(changed)==4 and all(len(r['p'])==8 for r in extra+changed),'different sample')
    return sorted(next8+changed+extra,key=lambda r:order(next(o for o in r['options'] if o['b']==r['best'])))
def run():
    f=actual66()
    for _ in range(180):
        if (HOME66/'nested.json').exists():break
        check66();time.sleep(2)
    else:raise RuntimeError('missing nested')
    names=[str(HOME66/n/'children') for n in ['leaders','maxproof']]
    load50(f,names)
    rows=goals()
    first=[r for r in rows if r['p'].startswith('704080')]
    other=[r for r in rows if r not in first]
    require(len(first)==8 and len(other)==6,'wrong partition')
    if 'decisions' in sys.argv:
        attempt66(f,other,'decisions',10,18,take_all=True)
    else:
        attempt66(f,first,'follow',12,14,take_all=True)
    check66()
    if not all((HOME66/n/'tested.json').exists() for n in ['follow','decisions']):return
    more=names+[str(HOME66/n/'children') for n in ('follow','decisions')]
    load50(f,more)
    overlap=[p.hex() for p in f.frontier() if rt(p) in f.trees]
    atomic(HOME66/'overlap.json',dict(base=HASH65,hits=overlap))
    print('INTERSECT',overlap,flush=True)
if __name__=='__main__':run()

