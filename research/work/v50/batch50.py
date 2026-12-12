"""Second-pass ranking on both blocking replies, with separate root and interior budgets."""
from shape50 import *
def rescore6(p):
    require(safe(),'stopped')
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            a=query(u,p,6500)
            return dict(path=p.hex(),rows=a)
        finally:u.close()
def main50():
    f=faster();shapes=read(U/'ranked4.json')
    rows={d['path']:d['rows'] for d in read(U/'shape6.json')};jobs={};best={}
    for d in shapes:
        p=bytes.fromhex(d['prefix'])
        if p[:4] in best or (len(best)>=20 and d['cost']>29):continue
        best[p[:4]]=d
        for w in d['miss']:
            q=p+bytes([w])
            if not rows[q.hex()] or min(score(x) for x in rows[q.hex()])>=25:jobs[q.hex()]=q
    with mp.get_context('fork').Pool(13,maxtasksperchild=5) as pool:
        docs=pool.map(rescore6,list(jobs.values()),chunksize=1)
        atomic(U/'long6.json',docs)
        for r in docs:rows[r['path']]=r['rows']+rows[r['path']]
        acts=pool.map(options,[(bytes.fromhex(d['prefix'])+bytes([w]),rows[d['prefix']+bytes([w]).hex()],0) for d in best.values() for w in d['miss']],chunksize=1)
    atomic(U/'arms6.json',acts)
    table={r['p']:r['options'] for r in acts}
    for d in best.values():
        a=bytes.fromhex(d['prefix']);tags=[]
        for w in d['miss']:
            p=a+bytes([w]);opt=weighted(p,table[p.hex()])
            if opt:tags.append([co(w),co(opt[0]['b']),opt[0]['value'],len(opt[0]['miss'])])
        print('PAIR',seq(a),tags,flush=True)
if __name__=='__main__':main50()
