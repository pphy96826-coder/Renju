"""A complete reply certificate for one unranked edge. Retain the whole set alongside its projection."""
from force52 import *
import repair51
def run():
    f=search52();grow(f);q=P12;b=moves('J11')[0];a=q+bytes([b]);k=rt(a)
    meta=read(HOME52/'all.json');raw=(HOME52/'all-lines.json.gz').read_bytes()
    require(meta['base']==BASE and meta['profile']==ident8() and meta['a']==a.hex() and sha(raw).hex()==meta['hash'],'all responses')
    rows=json.loads(gzip.decompress(raw));n=len(rows);src={}
    for d in pack(str(HOME52/'all-hard')):
        require(d['closed'] and len(d['proofs'])==1,'unfinished witness')
        rows.extend(d['proofs'])
    with tempfile.TemporaryDirectory(dir=HOME52) as td:
        u=Local8(td);u.counts=Counter()
        try:
            legal=[w for w in check_action(u.r,q,b) if V.in_area(w,a)]
            require(legal==meta['legal'] and len(rows)==len(legal)==142,'generated set')
            for item in rows:
                g=item['graph'];p=bytes(g['path']);w=p[-1];req=required(V,g)
                require(p[:-1]==a and w in legal and w not in src,'different child')
                require(verify(u.r,p,g,8,req,u.pins,35)==item['nodes'] and validate8(g,req,repair8.profile,35).hex()==item['digest'],'child proof')
                require(all(f.rank[(k[0],bytes.fromhex(j))][:8]==order for j,order in req.items()),'child rank')
                src[w]=V.from_json(g)
            require(set(legal)==set(src),'incomplete universal edge')
            # No native top-eight exists here. Preserve its observed prefix, then list
            # the unresolved-by-VCF responses first, then the verified forced wins.
            prior=V.ranks(u.e,a,legal,[],8,180)
            require(prior==list(moves('F9 A15')),'native prefix changed')
            order=prior+sorted(set(legal)-set(prior),key=lambda w:(src[w][0]=='g',V.rate(w,a),-w),reverse=True)
            ws=order[:8];method='universal-142'
            require(not f.rank.get(k) or f.rank[k]==ws,'existing commitment')
            u.db.execute('INSERT OR IGNORE INTO extra VALUES(?,?,?,?,?)',(*k,bytes(ws),a,method))
            require(u.db.execute('SELECT ord,method FROM extra WHERE h=? AND a=?',k).fetchone()==(bytes(ws),method),'conflict')
            supplements(f)
            projection=('g',b,tuple(ws),{w:src[w] for w in ws})
            x=u.issue(q,projection)
            repair51.HOME51=HOME52;repair51.receipt({rt(q):x},'full-edge')
            atomic(HOME52/'universal.json',dict(base=BASE,profile=ident8(),a=a.hex(),native=prior,projection=ws,
                order=order,method=method,digest=x['digest'],children={co(w):t['digest'] for w,t in zip(src,rows)},tactical=n))
            print('UNIVERSAL',seq(a),len(src),seq(ws),x['nodes'],flush=True)
        finally:u.close()
    inputs=read(HOME52/'south-stage9/index.json')['labels']+['../solver-v52/full-edge']
    pairs=chosen([('E11','G11')])
    doc=stage(f,pairs,inputs,'../solver-v52/universal-stage')
    print('END UNIVERSAL',doc['left'],flush=True)
if __name__=='__main__':run()


