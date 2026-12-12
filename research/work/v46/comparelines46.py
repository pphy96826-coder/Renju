"""Compare the policy tree by move, ignoring internal node numbering."""
from match46 import *
def compare(a,b,p,stats):
    if 'subs' not in a or 'subs' not in b:
        require(('subs' in a)==('subs' in b),'branch changed')
        stats['leaves']+=1
        if cl.js(a)!=cl.js(b):stats['other_line']+=1
        return
    require(a['black']==b['black'] and set(a['subs'])==set(b['subs']),'changed decision')
    stats['expanded']+=1
    def expand(x):
        return {w:tuple(line) for line,m in x['groups'] for w in points(int(m,16))}
    x=expand(a);y=expand(b)
    require(set(x)==set(y),'different White set')
    stats['leaves']+=len(x);stats['other_line']+=sum(x[k]!=y[k] for k in x)
    for w,v in a['subs'].items():compare(v,b['subs'][w],p+bytes([a['black'],int(w)]),stats)
if __name__=='__main__':
    C.init();result={}
    try:
        for w in moves('A15 H6 F8'):
            q=P7+bytes([w]);b=Batch()
            try:
                t=readproof(w)
                a=baseline(q,t,b);z=verify_hits(q,t,b);stats=collections.Counter()
                compare(a,z,q,stats);h={tag:sha(cl.js(compile_doc(q,tree))).hex() for tag,tree in [('classic',a),('batch',z)]}
                for row in read(OUT/'compared.json')['cases']:
                    if row['key']==co(w):
                        require(all(row['methods'][name]['digest']==dg for name,dg in h.items()),'not deterministic')
                print(co(w),dict(stats),flush=True)
                result[co(w)]=dict(stats=stats,digests=h)
            finally:b.close()
        atomic(OUT/'lines.json',result)
    finally:C.judge.close()

