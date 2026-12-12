"""Retain only distinct new candidates which match or improve the 8-reply floor."""
from drive74 import *
from functools import lru_cache
@lru_cache(1)
def candidates():
    doc=read(HOME66/'maximin.json')
    rows={x['p']:x for x in doc['rows']}
    extra=read(D74/'opening-extra/complete.json')
    require(extra['profile']==ident8() and extra['ms']==doc['ms']==2100,'different floor tasks')
    added=[]
    for r in extra['rows']:
        p=bytes.fromhex(r['p'])
        if board(p) in V.proof_pins(True):continue
        opts=rows[r['p']]['options'];floor=max(z['floor'] for z in opts if not z['shadow'])
        for z in r['options']:
            if z['b'] in {x['b'] for x in opts}:continue
            if z['floor']<floor or z['shadow']:continue
            require(len(z['after'])==8 and len(set(z['ws']))==len(z['ws'])==8 and min(c['value']['rate'] for c in z['after'])==z['floor'],'incomplete scores')
            opts.append(z)
            added.append((p,z))
    return rows,added
def extend(f,alt,u):
    rows,added=candidates()
    for p,z in added:
        b=z['b']
        if any(x==b for x,_,__ in alt[p]):continue
        a=p+bytes([b]);ws=z['ws']
        require(check_action(u.r,p,b) and u.rank8(p,b)==ws,'new opening stale')
        f.rank[rt(a)]=ws;alt[p].insert(0,(b,ws,z['length']))
        for w,child in zip(ws,z['after']):
            q=a+bytes([w]);require(q==bytes.fromhex(child['q']),'different position')
            seed[rt(q)]=child['value']
        print('EXTEND',a.hex(),ws,z['floor'],flush=True)
