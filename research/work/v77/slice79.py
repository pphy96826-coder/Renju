"""Select the farthest compatible, successful template for every open White four."""
from library79 import *
def jobs():
    plans=readfile(DATA/'ranks79.json')
    trials=json.loads(gzip.decompress((DATA/'direct79.json.gz').read_bytes()))
    index={h:a for a,b in snapshot()[1] for h in readfile(DATA/(b+'.json'))['depths']}
    todo=defaultdict(list)
    for q in unresolved(OUT79):
        w=name(q[1]);v=name(q[3])
        for r,t in zip(plans[w],trials[w]):
            require(r['src']==t['src']and t['k']==r['k'],'metadata')
            if pt(r['b'])!=q[2]or t['points'][v]<0:continue
            if r['sourceW']!=v:continue
            k=r['k'];u=q.translate(tr.INV[k]);src=bytes([112,u[3],u[2],u[1]])
            a=index.get(src.hex(),'E11')
            require(src[:3] in ROOTS and name(src[1])==r['src']and a!='E11','preimage')
            todo[a].append([src,k,q])
            break
    return todo
def pick(job):
    a,jobs=job
    data={};counts=Counter()
    with (INDEX/(a+'.bin')).open('rb')as f:
        while True:
            try:q,t=marshal.load(f)
            except EOFError:break
            for src,k,Q in jobs:
                if src[2]not in q[::2]or src[1]not in q[1::2]or src[3]not in q[1::2]:continue
                v=q.translate(tr.D4[k])
                alpha=key(v).hex()
                r=data.setdefault(Q.hex(),{})
                r[alpha]=[tr.D4[k][t]if type(t)is int else tr.turn(t,k),name(src[1]),k]
                counts[Q.hex()]+=1
    require(len(data)==len(jobs),'slice missing')
    tr.write(WORK/('d4-'+a+'.json.gz'),data)
    print(a,counts,flush=True)
if __name__=='__main__':
    pending=jobs();print('slices',sum(map(len,pending.values())),flush=True)
    with mp.get_context('fork').Pool(5)as pool:pool.map(pick,pending.items())
