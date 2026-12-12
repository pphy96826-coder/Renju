"""Validate every exported task, assembled parent and displayed ranked branch. Optional original judge."""
from closure44 import root,closure43 as A
import replay43 as B
import sqlite3,json,gzip,sys
from pathlib import Path
S=root/'sealed-6'
def load(f):return json.loads(f.read_bytes())
def demand(ok):A.demand(ok,'audit failed')
def subset(graph,ranks):
    used={};seen=set()
    def walk(q,i):
        if i in seen:return
        seen.add(i)
        z=graph['nodes'][i]
        if 'white' not in z:return
        a=q+bytes([z['black']]);k=B.raw(a).hex()
        used[k]=ranks[k]
        for w,j in z['white'].items():walk(a+bytes([int(w)]),j)
    walk(bytes(graph['path']),0)
    return used
def run(judge):
    db=sqlite3.connect((S/'snapshot.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
    r=None
    if judge:
        sys.path.insert(0,str(Path.cwd()))
        import source_h8_rapfi_width_v21 as V
        from stage import Referee
        r=Referee()
    profiles={}
    counts={}
    try:
        for k,text in db.execute('select id,spec from profile'):
            spec=json.loads(text)
            demand(A.digest(text.encode())==k)
            if spec['width']==4:
                profiles[spec['cap']]=k
                if judge:
                    demand(A.digest(Path(V.__file__).read_bytes()).hex()==spec['verifier'])
                    demand(A.digest(Path('course-proof').read_bytes()).hex()==spec['scope']['referee'])
        def check(x,label,stored=True):
            g=x['graph'];q=bytes(g['path']);cap=x.get('cap',35)
            key=profiles[cap];h=B.validate(g,x['ranks'],key,cap)
            if 'digest' in x:demand(h.hex()==x['digest'])
            if 'path' in x:demand(A.group(q)==x['path'])
            if stored:demand(db.execute('select 1 from witness where id=? and profile=? and pos=? and verified=1',(h,key,A.pos(q))).fetchone()==(1,))
            if judge:
                n=V.verify_phase(r,g,q,4,x['ranks'],V.proof_pins(True),max_ply=cap)
                demand(n==len(g['nodes']) and V.graph_within(r,g,q,35)==x.get('within35',True))
            counts[label]=counts.get(label,0)+1
            return key,q,h
        tasks=load(S/'selected-proofs.json')
        verified=set(db.execute("select profile,path,result from task where status='verified'"))
        demand({check(t,'task') for t in tasks}==verified and len(tasks)==len(verified)==load(S/'seal.json')['verified_tasks'])
        for f in sorted(root.glob('front-*.json')):
            for rec in load(f)['joined']:check(rec,'joined')
        meta=load(root/'parent-7052.json')
        buf=(root/meta['file']).read_bytes()
        demand(A.digest(buf).hex()+'.json.gz'==meta['file'])
        item=json.loads(gzip.decompress(buf));key,p,h=check(item,'J8')
        demand((key,p,h) in verified and key.hex()==item['profile'] and meta['digest']==h.hex() and meta['nodes']==len(item['graph']['nodes']))
        path=root/'end-6'/'checkpoint'/'width-v21'
        ranks={tag:load(path/(tag+'-progress.json'))['ranks'] for tag in ('7061','7060','7051','7052')}
        def compatible(a,m):
            live=ranks[a[:2].hex()];n=0
            for b,v in m.items():
                old=live.get(b,[])
                demand(old[:len(v)]==v[:len(old)])
                n+=len(old)<len(v)
            return n
        demand(compatible(p,item['ranks'])==load(S/'seal.json')['required_extensions'])
        doc=load(root/'map.json')
        buf=(root/'map.json.gz').read_bytes()
        demand(A.digest(buf).hex()==doc['sha256'] and key==A.digest(A.js(doc['scope'])))
        for row,parent in zip(json.loads(gzip.decompress(buf)),doc['cases'],strict=True):
            a=bytes(row['path']);order=row['order'];sub=row['children'];union={}
            demand(A.group(a)==row['prefix']==parent['prefix'] and parent['counts']==row['counts'])
            demand(len(order)==len(set(order))==4 and ranks[a[:2].hex()][B.raw(a).hex()][:4]==order)
            demand(set(sub)=={str(w) for w in order if row['counts'][A.group([w])]})
            for w,child in sub.items():
                g=child['graph'];rr=subset(g,row['ranks']);union.update(rr)
                demand(bytes(g['path'])==a+bytes([int(w)]) and child['hash']==A.digest(A.js(g)).hex())
                demand(len(g['nodes'])==child['checks']==row['counts'][A.group([int(w)])])
                check(dict(graph=g,ranks=rr),'viewer',False)
            demand(row['ranks']==union);compatible(a,union)
        print('REFEREE' if judge else 'STRUCTURE',counts,'OK',flush=True)
    finally:
        if r:r.close()
        db.close()
if __name__=='__main__':run('--judge' in sys.argv)
