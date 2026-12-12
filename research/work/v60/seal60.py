"""Fast incremental boundary replay; no relaxed test and no change to the registered Black choices."""
from load60 import *
def edges(f,dest):
    start=time.monotonic()
    seal51.verify_edges(f);seal51.book=f.rank
    prev=read(S59/'edges.json')['boundary']
    raw=(S59/prev['file']).read_bytes()
    require(sha(raw).hex()==prev['file'].split('.')[0]=='afd7c17b4f58efd7981fd9803b34e92061f4815a84f1e576df3b11b0a189b25b','bad baseline edges')
    old={bytes(x['graph']['path']):x for x in json.loads(gzip.decompress(raw))}
    items=boundary(f);todo=[];out=[];reused=[]
    for key in sorted(items):
        q,t=items[key];before=old.get(q)
        if before:
            g=V.plan_json(q,t)
            if g==before['graph']:
                reg=required(V,g)
                require(all(f.rank[(q[:2].hex(),bytes.fromhex(k))][:8]==v for k,v in reg.items()),'unfrozen')
                require(before['digest']==validate8(g,reg,repair8.profile,35).hex(),'digest mismatch')
                out.append(before);reused.append(q.hex());continue
        todo.append((q,t))
    t0=time.monotonic()
    if todo:
        n=min(len(todo),10)
        todo.sort(key=lambda item:-len(V.plan_json(*item)['nodes']))
        with mp.get_context('fork').Pool(n) as pool:
            for part in pool.imap_unordered(seal51.link_chunk,[[row] for row in todo],chunksize=1):out.extend(part)
    out.sort(key=lambda x:x['graph']['path'])
    require({rt(bytes(z['graph']['path'])) for z in out}==set(items) and len(out)==len(items),'boundary coverage')
    blob=gzip.compress(js(out).encode(),compresslevel=4,mtime=0)
    name=sha(blob).hex()+'.json.gz';(dest/name).write_bytes(blob)
    rec=dict(file=name,count=len(out),nodes=sum(x['nodes'] for x in out),seconds=time.monotonic()-start)
    atomic(dest/'edges.json',dict(profile=ident8(),open=obligations(f),boundary=rec))
    atomic(dest/'retained.json',dict(reused=reused,source=prev['file'],replayed=len(todo),seconds=time.monotonic()-t0))
    print('EDGES',len(f.gaps),len(reused),len(todo),rec,flush=True)
def selectdb(f,mode):
    path=HOME60/(mode+'.sqlite')
    require(path.exists(),'absent extension')
    repair8.STORE=seed50.stitch8.STORE=path;supplements(f)
def commit(f,dest,labels):
    locked60();where=HOME60/dest;where.mkdir(exist_ok=True)
    require(not (where/'index.json').exists() and not (where/'delta.json').exists(),'already sealed')
    base={k:f.ready[k] for k in f.maximal};old=set(f.ready)
    previous={rt(p):p for p in f.frontier()}
    solved=apply(f,[str(HOME60/n) for n in labels])
    require(solved and set(old)<=set(f.ready) and not f.bypassed,'no new claims or coverage lost')
    left={rt(p) for p in f.frontier()}
    require(left==set(previous)-set(solved),'moved obligation')
    stage=[];offset=None;switches={};attached=[];promoted={};bypass=set()
    extra=supplements(f,where/'extra.json')
    report=report8(f);atomic(where/'pressure.json',report);atomic(where/'parent-paths.json',[f.paths[k].hex() for k in f.ready])
    atomic(where/'next.json',dict(profile=ident8(),groups=impacts(f)))
    cover=cover_actual(f);atomic(where/'coverage.json',cover)
    edges(f,where)
    carried=[];changed=[];profile=bytes.fromhex(ident8())
    for k in f.maximal:
        p=f.paths[k]
        if k in base and (base[k] is f.ready[k] or base[k]==f.ready[k]):
            g=V.plan_json(p,base[k]);carried.append(validate8(g,required(V,g),profile,35).hex())
        else:changed.append(k)
    require(len(set(carried))==len(carried) and (changed or solved),'bad delta')
    m=dict(profile=ident8(),previous=HASH59,parents=len(f.ready),open=len(f.gaps),roots=len(f.maximal),
       missing=len(left),bypassed=len(f.bypassed),labels=labels,reused=carried,new=len(changed),extra=extra,
       closed=sorted(previous[k].hex() for k in solved),replaced=sorted(previous[k].hex() for k in bypass),
       offset=offset,alternatives=promoted,stage=stage,switches=switches,attached=attached,all4=sorted(seq(f.paths[k]) for k in f.ready if len(f.paths[k])==4))
    print('PROMOTE',len(changed),len(carried),len(f.ready),len(f.gaps),len(left),flush=True)
    f.maximal=changed;publish(f,where,max(1,min(12,len(changed))),balanced=True)
    atomic(where/'delta.json',m);print('SEALED',dest,m['missing'],flush=True)

def supports(dest,m):
    prev=read(S59/'frontier.json')['paths']
    initial={rt(bytes.fromhex(q)):q for q in prev}
    sources={}
    for name in m['labels']:
        found=set()
        for doc in pack(str(HOME60/name)):
            for item in doc['proofs']:
                g=item['graph'];visited=set()
                def walk(q,j):
                    if j in visited:return
                    visited.add(j);z=g['nodes'][j]
                    if rt(q) in initial:found.add(initial[rt(q)])
                    for w,n in z.get('white',{}).items():walk(q+bytes([z['black'],int(w)]),n)
                walk(bytes(g['path']),0)
        sources[name]=sorted(found)
    require(set(m['closed'])==set().union(*map(set,sources.values())),'different sources')
    atomic(dest/'support.json',dict(profile=ident8(),base=HASH59,labels=sources))
    print('SOURCES',[(name,len(v)) for name,v in sources.items() if v],flush=True)

def run():
    dest='result'
    for _ in range(360):
        if (HOME60/'joint.json').exists():break
        locked60();time.sleep(4)
        log=(HOME60/'join60.log').read_text()
        if 'Traceback (most recent call last)' in log:raise RuntimeError('joint run stopped')
    else:raise RuntimeError('missing final batch')
    f=restore60()
    refs=read(HOME60/'joint.json')
    require(refs['base']==HASH59 and refs['profile']==ident8(),'source')
    labels=refs['labels']
    require(labels==['joint-issued'],'wrong input')
    root=HOME60/dest
    if not (root/'delta.json').exists():commit(f,dest,labels)
    doc=read(root/'delta.json')
    require(doc['labels']==labels and doc['previous']==HASH59,'bad publication')
    supports(root,doc)
    atomic(HOME60/('sealed-'+dest+'.json'),dict(release=dest,base=HASH59,sha256=sha((root/'delta.json').read_bytes()).hex()))
    print('END RELEASE',dest,doc['parents'],doc['open'],doc['missing'],len(doc['all4']),flush=True)
if __name__=='__main__':run()




