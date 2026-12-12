"""Export only additional positive claims bound to the archived generation of the width-eight frontier."""
from repair8 import *
def save8(labels):
    out=J8/'addendum';out.mkdir(exist_ok=True)
    metadata=read(J8/'fold2/delta.json');scope8=read(J8/'scope.json')
    require(metadata['profile']==scope8['id']==ident8(),'profile')
    old={};kept=[];extras={}
    with sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True) as db:
        for h,k,v,q,method in db.execute('SELECT * FROM extra WHERE h=?',('7042',)):
            old[k.hex()]=list(v)
    for p,ws,_ in read(J8/'fold2/extra.json'):
        path=bytes.fromhex(p)
        if p.startswith('7042'):require(old[board(path).hex()]==ws,'changed')
    for label in labels:
        d=J8/label
        if not (d/'summary.json').exists():continue
        require(read(d/'summary.json')['complete'],'unfinished')
        for fp in sorted(d.glob('*.json.gz')):
            block=json.loads(gzip.decompress(fp.read_bytes()))
            for r in block['items']:
                for item in r['proofs']:
                    g=item['graph'];q=bytes(g['path']);rank=required(V,g)
                    require(q.startswith(moves('H8 G11 I9 G9')) and validate8(g,rank,bytes.fromhex(ident8()),35).hex()==item['digest'],'proof')
                    for k,v in rank.items():
                        if k in old:require(v==old[k],'rank split')
                    kept.append(dict(label=label,**item))
    atomic(out/'ranks.json',old)
    payload=gzip.compress(js(kept).encode(),mtime=0)
    (out/'subtrees.json.gz').write_bytes(payload)
    atomic(out/'index.json',dict(file=sha(payload).hex(),count=len(kept),labels=labels,profile=ident8(),
       path4=[x['digest'] for x in kept if len(x['graph']['path'])==4],utc=time.strftime('%F %T UTC',time.gmtime())))
    print('ADDENDUM',len(kept),sum(t['nodes'] for t in kept),flush=True)
if __name__=='__main__':save8(sys.argv[1:])
