"""Fold verified repair tasks into the old forest. Reuse certificates for unchanged maximal components by identity."""
from repair8 import *
import cascade49
def supplements(f,write=None):
    with sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True) as db:
        require(db.execute('SELECT * FROM profile').fetchall()==[(ident8(),)],'profile')
        extra=[]
        for h,k,v,path,method in db.execute('SELECT * FROM extra ORDER BY h,a'):
            ws=list(v);key=(h,k);prior=f.rank.get(key,[])
            require(ws[:len(prior)]==prior and len(ws)==len(set(ws))==8 and not set(path)&set(ws) and rt(path)==key,'extra rank')
            f.rank[key]=ws;extra.append([path.hex(),ws,method])
    db.close()
    if write:atomic(write,extra)
    return len(extra)
def items8(label,required_complete=True):
    path=J8/label;plan=read(path/'plan.json');n=plan['chunk']
    require(plan['profile']==ident8(),'profile')
    if required_complete:require(read(path/'summary.json')['complete'],'incomplete sweep')
    for i in range(0,len(plan['paths']),n):
        f=path/(str(i)+'.json.gz')
        if not f.exists() and not required_complete:continue
        block=json.loads(gzip.decompress(f.read_bytes()))
        require(block['profile']==plan['profile'] and [r['path'] for r in block['items']]==plan['paths'][i:i+n],'path mismatch')
        yield from block['items']
def attach8(f,labels):
    profile=bytes.fromhex(ident8());summary=Counter();solved=set();tried=set()
    for label in labels:
        for row in items8(label):
            p=bytes.fromhex(row['path']);k=rt(p);tried.add(k)
            if row['closed']:
                require(len(row['proofs'])==1 and bytes(row['proofs'][0]['graph']['path'])==p,'wrong target')
                solved.add(k)
            for x in row['proofs']:
                g=x['graph'];q=bytes(g['path']);j=rt(q);req=required(V,g)
                require(q.startswith(p) and len(g['nodes'])==x['nodes'] and validate8(g,req,profile,35).hex()==x['digest'],'digest')
                require(all(f.rank[(j[0],bytes.fromhex(b))][:8]==ws for b,ws in req.items()),'binding')
                if j not in f.trees:
                    f.trees[j]=V.from_json(g);summary['inserted']+=1
                summary['proofs']+=1
    summary.update(tried=len(tried),solved=len(solved))
    return dict(summary)
def fold8(labels,dest):
    f=load_forest();before=set(f.maximal);formerly=set(f.ready)
    dest.mkdir(exist_ok=True);require(not (dest/'delta.json').exists(),'already sealed')
    rankcount=supplements(f,dest/'extra.json')
    summary=attach8(f,labels);f.propagate()
    require(formerly<=set(f.ready),'regression')
    persist=set(f.maximal)&before
    index=read(J8/'base/index.json')
    carried=[]
    for part in index['parts']:
        blob=(J8/'base'/part['file']).read_bytes()
        require(sha(blob).hex()+'.json.gz'==part['file'],'bad cached block')
        for x in json.loads(gzip.decompress(blob)):
            g=x['graph'];p=bytes(g['path']);k=rt(p)
            if k in persist:
                require(V.plan_json(p,f.ready[k])==g,'different maximal proof')
                carried.append(x['digest'])
    require(len(set(carried))==len(carried)==len(persist),'missing previous')
    from pressure8 import report8
    atomic(dest/'pressure.json',report8(f))
    allroots=len(f.maximal);f.maximal=[k for k in f.maximal if k not in persist]
    print('ATTACHED',summary,rankcount,'carried',len(carried),'new roots',len(f.maximal),flush=True)
    publish(f,dest)
    delta=dict(profile=ident8(),previous=len(before),previous_parents=len(formerly),parents=len(f.ready),roots=allroots,replay=len(f.maximal),reused=carried,
               labels=labels,rank_supplement=rankcount,summary=summary,open=len(f.gaps),missing=len(f.frontier()))
    atomic(dest/'delta.json',delta)
    print('DELTA',delta['parents'],delta['open'],delta['missing'],flush=True)
if __name__=='__main__':fold8(['probe','sweep'],J8/'fold1')

