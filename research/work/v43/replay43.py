"""Portable certificate-to-hash replay. --judge additionally requires the original puyue-i7-stage."""
import sys,json,gzip,sqlite3,hashlib
from pathlib import Path
import closure43 as A
D=A.D
def read(f):return json.loads((D/f).read_bytes())
need=A.demand
def raw(q):return bytes(sorted(q[::2]))+b'\xff'+bytes(sorted(q[1::2]))
def validate(graph,rank,profile,cap):
    seen={};ids={};used={}
    def walk(q,i):
        k=A.pos(q)
        need(0<=i<len(graph['nodes']) and len(q)%2==0 and len(q)<cap and len(set(q))==len(q) and max(q)<225,'node or position')
        if i in seen:
            need(seen[i]==k and i in ids,'transposition or cycle');return ids[i]
        seen[i]=k;z=graph['nodes'][i];data=z
        if 'white' in z:
            b=z['black'];a=q+bytes([b]);key=raw(a).hex();ws=z['order']
            need(set(z)=={'black','order','white'} and b not in q and b<225,'black')
            need(rank[key][:4]==ws and len(ws)==len(set(ws))==4 and set(z['white'])==set(map(str,ws)),'incomplete prefix')
            used[key]=ws
            data=dict(black=b,order=ws,children={str(w):walk(a+bytes([w]),z['white'][str(w)]).hex() for w in ws})
        elif 'vcf' in z:
            need(len(q)+2*len(z['vcf'])-1<=cap and z['vcf'],'length')
            for b in z['vcf']:
                need(b not in q and 0<=b<225,'occupied attack');q+=bytes([b])
        else:need(z.get('terminal')=='B five' and z['black'] not in q,'not self-contained')
        ids[i]=A.digest(profile+k+A.js(data))
        return ids[i]
    h=walk(bytes(graph['path']),0)
    need(len(seen)==len(graph['nodes']) and used==rank,'unreachable or extraneous rank')
    return h
def main():
    judge='--judge' in sys.argv
    if judge:
        sys.path.insert(0,str(Path.cwd()))
        import source_h8_rapfi_width_v21 as V
        from stage import Referee
        r=Referee()
    db=sqlite3.connect((D/'snapshot.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
    try:
        profiles={}
        for k,raw_spec in db.execute('select id,spec from profile'):
            spec=json.loads(raw_spec)
            if spec['width']==4:
                profiles[spec['cap']]=k
                if judge:
                    need(A.digest(Path(V.__file__).read_bytes()).hex()==spec['verifier'],'verifier changed')
                    need(A.digest(Path('course-proof').read_bytes()).hex()==spec['scope']['referee'],'judge changed')
        certs=read('selected-proofs.json')
        dbset={(k,q,h) for k,q,h in db.execute("select profile,path,result from task where status='verified'")}
        used=set()
        newer=read('reuse43.json')['published'] if (D/'reuse43.json').is_file() else []
        for idx,x in enumerate(certs+newer):
            g=x['graph'];q=bytes(g['path']);cap=x.get('cap',35)
            key=profiles[cap]
            h=validate(g,x['ranks'],key,cap)
            need(h.hex()==x['digest'] and A.group(q)==x['path'],'mismatched receipt')
            if idx<len(certs):
                need(x['checked']==len(g['nodes']),'count')
                used.add((key,q,h))
            if judge:
                n=V.verify_phase(r,g,q,4,x['ranks'],V.proof_pins(True),max_ply=cap)
                need(n==len(g['nodes']) and V.graph_within(r,g,q,35)==x.get('within35',True),'judge or cap')
        need(dbset==used and len(certs)==len(used),'wrong task')
    finally:
        db.close()
        if judge:r.close()
    doc=read('closure.json');note=read('repair.json');raw_bytes=(D/'repair.json.gz').read_bytes()
    need(note['snapshot']==doc['snapshot']==A.digest((D/'snapshot.sqlite3').read_bytes()).hex(),'snapshot mismatch')
    need(A.digest(raw_bytes).hex()==note['archive'] and A.digest((D/'closure.json').read_bytes()).hex()==read('closure-dual.json')['index'],'archive digest')
    fixes=json.loads(gzip.decompress(raw_bytes))
    count=sum(A.verify(g,judge) for g in fixes)
    need(count==note['stats']['rechecked_nodes'] and len(fixes)==note['stats']['resolved'],'repair mismatch')
    need(len(fixes)+len(note['unresolved'])+len(note['deferred'])==note['eligible'],'unaccounted repairs')
    for w in [2,4]:
        b=gzip.decompress((D/('nopass-from-'+str(w)+'.json.gz')).read_bytes())
        need(A.digest(b).hex()==doc['profiles'][str(w)]['example']['sha256'],'closure mismatch')
        count+=A.verify(json.loads(b),judge)
    print('dual referee' if judge else 'structure',len(certs),'tasks',len(newer),'projections',len(fixes)+2,'all-reply certificates',count,'all-reply nodes')
if __name__=='__main__':main()
