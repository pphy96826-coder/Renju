from copy import deepcopy
from random import Random
from .demo import load_html,source,HERE,OUTPUT
from .api import from_v74,reduce,reduce_v74,reduce_rows,v74_template,compile_proof,ZONE,prefix,ref
from .verify import replay,verify,digest,TAG
import time,json

def check(b,msg='failed'):
    if not b:raise AssertionError(msg)

def negatives(data):
    q,proof=source(data,156875)
    p=q[:-1]
    r=reduce(p,proof)
    token=r['token']
    rejected=[]
    def bad(name,fn):
        try:fn()
        except ValueError:rejected.append(name);return
        raise AssertionError('accepted '+name)
    def resign(t):
        t['digest']=digest({k:v for k,v in t.items() if k!='digest'})
        return t
    def alter(name,fn):
        v=deepcopy(token)
        fn(v)
        bad(name,lambda:verify(p,resign(v)))
    bad('wrong board',lambda:verify(p[:-2],token))
    bad('too few moves',lambda:verify(p,token,8))
    bad('invalid digest',lambda:verify(p,dict(token,digest='dummy')))
    bad('zero limit',lambda:reduce(p,proof,0))
    bad('virtual pass as replacement',lambda:reduce(p,proof,candidates=[225]))
    bad('illegal prefix',lambda:reduce(bytes([112,113,0]),proof))
    bad('width eight',lambda:reduce(p,dict(proof,w={**dict(list(proof['w'].items())[:8]),'225':proof['w']['225']})))
    bad('no pass',lambda:reduce(p,dict(proof,w={k:v for k,v in proof['w'].items() if k!='225'})))
    alter('claimed unknown',lambda t:t.update(covered=sorted(t['covered']+[r['unknown'][0]])))
    alter('claimed duplicate',lambda t:t['covered'].append(t['covered'][-1]))
    alter('claimed occupied',lambda t:t.update(covered=[112]))
    alter('fake terminal',lambda t:t.update(rows=[[t['rows'][-1][0],1,-2]]))
    alter('cyclic graph',lambda t:t['rows'][-1].__setitem__(3,len(t['rows'])-1))
    alter('unearned distance',lambda t:t['rows'][-1].__setitem__(1,7))
    alter('false endpoint',lambda t:t['rows'][0].__setitem__(3,0))
    alter('occupied Black action',lambda t:t['rows'][-1].__setitem__(0,p[0]))
    alter('dropped response',lambda t:t['rows'][-1].__delitem__(slice(4,6)))
    # A position whose last stone turns a fake three to a real double three.
    def cell(c):return 15*(15-int(c[1:]))+ord(c[0])-65
    p=bytes(map(cell,'H8 A1 K8 C3 I7 E2 I10 F4 J6 O15 J7 J5 J9'.split()))
    b=cell('I8');e=cell('J10')
    B,W=prefix(p)
    check(ref.judge(B,W,b)[0]==ref.OK and ref.judge(B,W|1<<e,b)[0]==ref.THREES)
    fake=[[b,3,-1,0,1]]
    check(reduce_rows(p,fake,3,[e])['stats'].get('dependency_rechecks')==1)
    bad('double three in prefix',lambda:replay(p+bytes([e,b]),fake,3,[0]))
    # The same fork wins only when the replacement does not create a White counter.
    p=bytes([112,0,113,1,114,2,97])
    fork=[[115,3,-1,111,116]]
    r=reduce_rows(p,fork,3)
    check(3 not in r['covered'] and 4 not in r['covered'] and 180 in r['covered'])
    check(r['covered']==replay(p,fork,3,sorted(set(range(225))-set(p)))[0])
    bad('white counterwin',lambda:verify(p,resign(dict(r['token'],covered=[3]))))
    # A three-ply strategy cannot be used with only one remaining ply.
    # Extend to 33 plies, preserving the same potential fork.
    rng=Random(174)
    line=bytearray(p)
    while len(line)<33:
        for _ in range(9999):
            a=rng.randrange(225);c=rng.randrange(225)
            if {a,c}&{111,115,116}:continue
            v=bytes(line)+bytes([a,c])
            if len(set(v))!=len(v):continue
            try:prefix(v)
            except ValueError:continue
            line.extend((a,c));break
        else:raise AssertionError('prefix build')
    p=bytes(line)
    check(not reduce_rows(p,fork,19)['covered'])
    bad('absolute horizon',lambda:verify(p,resign(dict(r['token'],p=p.hex(),covered=[next(i for i in range(225) if i not in p)]))))
    return rejected

def compare(data,ids):
    summary=[];tokens=[]
    for k in ids:
        q,proof=source(data,k)
        p=q[:-1];free=sorted(set(range(225))-set(p))
        result=reduce(p,proof,9)
        check(q[-1] in result['covered'])
        t=time.perf_counter()
        r=reduce_v74(p,data['rows'],data['strategies'],k,9)
        batch=time.perf_counter()-t
        check(result['covered']==r['covered'])
        rows=r['token']['rows']
        t=time.perf_counter()
        pts,stats=replay(p,rows,9,free)
        direct=time.perf_counter()-t
        check(pts==r['covered'])
        v=verify(p,r['token'],9)
        check(v['depths']==r['depths'])
        area=0
        for x in p:area|=ZONE[x]
        outside=sum(not (area>>x)&1 for x in pts)
        tokens.append(dict(id=k,q=q.hex(),token=r['token']))
        summary.append(dict(id=k,p=p.hex(),covered=len(pts),tested=len(free),
                     outside=outside,inside=len(pts)-outside,template_nodes=len(rows),
                     batch_s=batch,pointwise_s=direct,batch_stats=r['stats'],audit=v['stats']))
        print('example',k,len(pts),outside,flush=True)
    (HERE/'samples.json').write_text(json.dumps(tokens,separators=(',',':')))
    return summary

def stress(data,n=144):
    rng=Random(20261212)
    cases=rng.sample([i for i,r in enumerate(data['rows']) if r[0]==3 and data['strategies'][r[5]][2]==-3],n)
    tested=passed=0
    for k in cases:
        q=bytes.fromhex(data['rows'][k][4])
        p=q[:-1]
        chosen=sorted([q[-1]]+rng.sample(sorted(set(range(225))-set(q)),5))
        r=reduce_v74(p,data['rows'],data['strategies'],k,9,chosen)
        check(q[-1] in r['covered'])
        pts,_=replay(p,r['token']['rows'],9,chosen)
        check(pts==r['covered'],str(k))
        tested+=len(chosen);passed+=len(pts)
    return dict(rows=n,points=tested,confirmed=passed)
if __name__=='__main__':
    data=load_html()
    rejected=negatives(data)
    print('rejected',len(rejected),flush=True)
    samples=compare(data,list(map(int,data['short'])))
    diff=stress(data)
    stats=dict(rejected=rejected,groups=len(samples),differential=diff,
       html=json.loads((OUTPUT/'Viewer-v74.json').read_bytes())['html'],
       totals={k:sum(s[k] for s in samples)for k in ('covered','tested','outside','inside','template_nodes','batch_s','pointwise_s')},
       audit={k:sum(s['audit'][k]for s in samples) for k in ('white','nodes','full')},examples=samples)
    (HERE/'tests.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats['totals'],stats['audit'],diff)
