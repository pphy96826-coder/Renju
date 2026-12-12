"""Check the two provisional splice types, the original rank prefixes, and the separate tactical replay."""
from release50 import validate8,ranks,key
from actual import prior_ranks
from rollback64 import D,read
import json,hashlib,gzip
def run():
    scope=read('../width8/scope.json')
    doc=read('stage.json');current=read('../v63/current.json')
    assert doc['profile']==scope['id'] and doc['base']==current['sha256']==hashlib.sha256((D.parent/'v63/result/delta.json').read_bytes()).hexdigest()
    base,earlier=prior_ranks(scope,D.parent/'v63/result')
    count=len(base);issued={}
    def check(c):
        g=c['graph'];p=bytes(g['path']);used=ranks(g)
        assert len(g['nodes'])==c['nodes'] and validate8(g,used,bytes.fromhex(scope['id']),35).hex()==c['digest']
        for h,ws in used.items():
            k=(p[:2].hex(),h)
            assert base.setdefault(k,ws)==ws
            prior=earlier.get(k,[])[:8]
            assert ws[:len(prior)]==prior
    for job in doc['verified']:
        c=json.loads(gzip.decompress((D/'attempts'/job['source']).read_bytes()))['claim']
        check(c);assert c['digest']==job['digest']
        issued[job['source']]=c
    before=set(read('../v63/result/frontier.json')['paths'])
    edges={z['path']:z for z in read('../v63/result/edges.json')['open']}
    def walk(g):
        seen=set()
        def visit(p,i):
            if i in seen:return
            seen.add(i);z=g['nodes'][i]
            yield key(p),z
            for w,j in z.get('white',{}).items():yield from visit(p+bytes([z['black'],int(w)]),j)
        return dict(visit(bytes(g['path']),0))
    direct=set();alternative=set()
    for job in doc['attached']:
        c=job['claim'];check(c);g=c['graph'];p=bytes(g['path'])
        assert job['p']==p.hex()
        src=walk(issued[job['source']]['graph'])
        for k,v in walk(g).items():
            a=src[k]
            assert {j:z for j,z in a.items() if j!='white'}=={j:z for j,z in v.items() if j!='white'}
        if job['kind']=='direct':assert p.hex() in before;direct.add(p.hex())
        else:
            assert job['old']==edges[p.hex()]['b']!=g['nodes'][0]['black']
            alternative.add(p.hex())
    dropped={h for h in before if any(h.startswith(q) for q in alternative)}
    assert before-set(doc['frontier'])==direct|dropped and direct==set(doc['stats']['direct']) and dropped==set(doc['stats']['superseded'])
    assert not set(doc['frontier'])-before and len(doc['frontier'])==doc['stats']['remaining']
    tg=read('complete.json')['rows']
    assert {key(bytes.fromhex(r['p'])) for r in tg if r['category']=='active'}=={key(bytes.fromhex(h)) for h in before}
    low=[r['p']+bytes([r['b'],r['w']]).hex() for r in tg if r['after']['rate']<.5]
    redirected=read('redirect.json')
    assert sorted(low)==sorted(redirected['tests'])
    for g in redirected['queue']:
        assert len(g['p']) in (4,8,12,16)
        for z in g['options']:assert z['move'] not in g['exclude']
    if (D/'retry.json').exists():
        for rec in read('retry.json')['rows']:
            if rec['claim']:check(rec['claim'])
    print('Verified',len(issued),'local proofs,',len(doc['attached']),'attached,',len(base)-count,'new search ranks,',len(low),'low-score redirects')
    print('Provisional',doc['stats'])
if __name__=='__main__':run()
