"""Index internal transpositions in verified positive witnesses, including shortcuts to previously unregistered boards."""
from pairs8 import *
def internal(f,labels):
    profile=bytes.fromhex(ident8());stats=Counter()
    for label in labels:
        for u in items8(label):
            for x in u['proofs']:
                g=x['graph'];q=bytes(g['path']);r=required(V,g)
                require(validate8(g,r,profile,35).hex()==x['digest'] and all(f.rank[(q[:2].hex(),bytes.fromhex(k))][:8]==v for k,v in r.items()),'index rank binding')
                seen=set()
                def walk(p,t):
                    k=rt(p)
                    if k in seen:return
                    seen.add(k)
                    if t[0]=='g':
                        b=t[1];a=p+bytes([b])
                        for w in t[2]:walk(a+bytes([w]),t[3][w])
                    if k not in f.trees:
                        f.trees[k]=t
                        stats['inserted']+=1
                        if k in f.paths:
                            stats['matched_parent']+=1
                            print('PRIOR',seq(p),t[0],flush=True)
                        if k in existing:stats['matched_hole']+=1
                walk(q,V.from_json(g))
    return dict(stats)
def lookup_before():
    allowed=set(read(J8/'fold1/delta.json')['reused']);docs={}
    for label in ['base','fold1']:
        p=J8/label
        for x in read(p/'index.json')['parts']:
            b=(p/x['file']).read_bytes()
            require(sha(b).hex()+'.json.gz'==x['file'],'cache digest')
            for d in json.loads(gzip.decompress(b)):
                if label=='base' and d['digest'] not in allowed:continue
                k=rt(bytes(d['graph']['path']))
                require(k not in docs,'duplicate')
                docs[k]=d
    return docs
def index8(labels,target):
    global existing
    dest=J8/target;dest.mkdir(exist_ok=True)
    require(not (dest/'delta.json').exists(),'immutable')
    f=restored();existing=set(map(rt,f.frontier()));prior=set(f.ready)
    cached=lookup_before();require(set(cached)==set(f.maximal),'parent cache')
    count=supplements(f,dest/'extra.json');before=set(f.trees)
    added=attach8(f,labels);stats=internal(f,['probe','sweep']+labels)
    f.propagate();require(prior<=set(f.ready),'regression')
    rep=report8(f);atomic(dest/'pressure.json',rep)
    proofs={k:f.paths[k].hex() for k in f.ready}
    atomic(dest/'parent-paths.json',list(proofs.values()))
    carried=[];new=[]
    for k in f.maximal:
        if k in cached and V.plan_json(f.paths[k],f.ready[k])==cached[k]['graph']:
            carried.append(cached[k]['digest'])
        else:new.append(k)
    print('RESULT',stats,added,len(f.ready),len(f.gaps),len(f.bypassed),len(existing),rep['pending'],len(carried),len(new),flush=True)
    f.maximal=new
    publish(f,dest,4)
    delta=dict(profile=ident8(),labels=labels,previous=len(cached),previous_parents=len(prior),parents=len(f.ready),roots=len(carried)+len(new),replay=len(new),
               reused=carried,rank_supplement=count,summary=added,internal=stats,open=len(f.gaps),missing=rep['pending'],bypassed=len(f.bypassed))
    atomic(dest/'delta.json',delta)
    print('DELTA2',delta['parents'],delta['open'],delta['missing'],flush=True)
if __name__=='__main__':index8(['pairs'],'fold2')
