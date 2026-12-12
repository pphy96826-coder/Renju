from fold59 import *
from types import SimpleNamespace
f=SimpleNamespace(rank={},trees={})
repair8.forest=f
repair8.STORE=DB59;repair8.profile=bytes.fromhex(read(HOME59/'sample.json')['profile'])
for h,ws,*_ in read(S58/'extra.json')+read(HOME59/'sample-ranks.json'):
    f.rank[rt(bytes.fromhex(h))]=ws
def bind(p,t):
    if t[0]!='g':return t
    a=p+bytes([t[1]]);ws=f.rank.get(rt(a),[])[:8]
    require(len(ws)==8,'unknown rank')
    acc={}
    for v in ws:
        q=a+bytes([v])
        sub=bind(q,t[3][v]) if v in t[3] else u.direct(q)
        if not sub:
            print("UNSOLVED",q.hex(),u.r.ask(q,lines=[],search=True),flush=True)
            return
        acc[v]=sub
    return ('g',t[1],tuple(ws),acc)
def install(p,t):
    k=rt(p)
    if k in f.trees:return
    f.trees[k]=t
    if t[0]=='g':
        for v,q in t[3].items():install(p+bytes([t[1],v]),q)
for n in ('test-0','test-3'):
    for h in read(HOME59/n/'plan.json')['tasks']:
        for c in json.loads(gzip.decompress((HOME59/n/(h+'.json.gz')).read_bytes()))['proofs']:
            g=c['graph']
            require(validate8(g,required(V,g),repair8.profile,35).hex()==c['digest'],'source')
            install(bytes(g['path']),V.from_json(g))
out={}
with tempfile.TemporaryDirectory(dir=HOME59) as td:
    u=Local8(td);u.counts=Counter()
    try:
        for n,row in read(HOME59/'rebound.json')['arms'].items():
            for h in read(HOME59/n/'plan.json')['tasks']:
                x=json.loads(gzip.decompress((HOME59/n/(h+'.json.gz')).read_bytes()))
                for c in x['proofs']:
                    if c['digest'] not in row['changed']:continue
                    g=c['graph'];q=bytes(g['path']);t=bind(q,V.from_json(g))
                    if not t:continue
                    d=u.issue(q,t)
                    print(n,len(g['nodes']),d['nodes'],d['digest']==row['changed'][c['digest']],flush=True)
                    require(d['digest']==row['changed'][c['digest']],'different witness')
                    out[c['digest']]=d
    finally:u.close()
require(len(out)==8,'count')
atomic(HOME59/'rebuilt.json',out)


