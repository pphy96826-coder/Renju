"""Compute, separately replay, and retain a single versioned tactical witness."""
import short70 as m
from short70 import C,lib,ROOT,encoded
import json,hashlib,time,statistics,sys
lib.check73.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_int,C.c_int,C.c_char_p,C.c_int,C.POINTER(C.c_int)]
lib.check73.restype=C.c_int
def replay(p,limit,b,d,witness):
    counts=(C.c_int*2)()
    if not lib.check73(p,len(p),limit,b,d,witness,len(witness),counts):
        raise ValueError('native witness replay failed')
    return dict(nodes=counts[0],white=counts[1])
def checked(p,budget=100000,mode=2,hint=-1,limit=10,locked=-1):
    p=bytes(p)
    if (any(type(v)!=int for v in (budget,mode,hint,limit,locked))
        or not 0<=budget<2**63 or not 0<=mode<=3 or not 1<=limit<=10
        or not -1<=locked<225 or not -1<=hint<225):
        raise ValueError('invalid settings')
    raw=lib.probe10(p,len(p),limit,budget,mode,hint,1,locked)
    if not raw:raise ValueError('invalid prefix')
    head,tag,tail=raw.partition(b',"proof":')
    doc=dict(p=p.hex(),limit=min(limit,35-len(p)),mode=mode,budget=budget,hint=hint,locked=locked,
             **json.loads(head+b'}' if tag else head))
    if doc['status']=='WIN':
        if not tag or not raw.endswith(b'}') or (locked!=-1 and doc['b']!=locked):
            raise ValueError('invalid report')
        witness=tail[:-1]
        start=time.perf_counter_ns()
        doc['checked']=replay(p,doc['limit'],doc['b'],doc['d'],witness)
        doc['checked']['us']=(time.perf_counter_ns()-start)//1000
        doc['token']=m.token(doc,hashlib.sha256(witness).hexdigest())
    return doc
def restore(marker):
    z=checked(bytes.fromhex(marker['p']),**{k:marker[k] for k in ('budget','mode','hint','limit','locked')})
    if z.get('token')!=marker:raise ValueError('incompatible marker')
    return z['checked']
def controls():
    from independent70 import selftest
    import independent70
    ordinary=independent70.verify
    def check(doc,unused):
        t=doc['proof']
        if doc.get('status','WIN')!='WIN':raise ValueError('status')
        return replay(bytes.fromhex(doc['p']),doc['limit'],doc.get('b',t['b']),doc.get('d',t['d']),encoded(t))
    independent70.verify=check
    try:return selftest(None)
    finally:independent70.verify=ordinary
def run():
    tests=controls()
    results=[]
    for name in ['sample70.json','sample-extra.json']:
        for r in json.loads((ROOT/name).read_bytes()):
            p=bytes.fromhex(r['p']);start=time.perf_counter_ns()
            z=checked(p);wall=round((time.perf_counter_ns()-start)/1000)
            if z.get('token'):
                t=z['token']
                if t!=m.leaf(m.reopen(p,t)) or restore(t)['white']!=z['checked']['white']:raise ValueError('identity')
            results.append(dict(group=r['group'],wall=wall,source=name,**z))
    wins=[r for r in results if 'token' in r]
    stats=dict(tests=tests,version=m.VERSION,total=len(results),wins=len(wins),
               proof_nodes=sum(r['checked']['nodes'] for r in wins),white=sum(r['checked']['white'] for r in wins),
               verify_us=statistics.median(r['checked']['us'] for r in wins),
               sealed_us=statistics.median(r['wall'] for r in wins),
               seal_code=hashlib.sha256((ROOT/'witness73.cpp').read_bytes()).hexdigest())
    print(stats,flush=True)
    return dict(summary=stats,results=results)
if __name__=='__main__':(ROOT/sys.argv[1]).write_bytes(encoded(run()))
