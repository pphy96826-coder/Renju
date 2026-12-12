"""Only ranks strictly required by newly issued certificates may be added to the candidate."""
from jump64 import *
DB64=HOME64/'order.sqlite'
def inputs64(f):
    doc=read(HOME64/'stage.json')
    require(doc['base']==HASH63 and doc['profile']==ident8() and len(doc['attached'])==2,'staging')
    claims={};prefixes={rt(p):p for p in f.frontier()}
    for job in doc['attached']:
        q=bytes.fromhex(job['p']);k=rt(q);claim=job['claim']
        if job['kind']=='direct':
            require(prefixes[k]==q,'not a target')
            claims[k]=claim
        else:
            require(job['kind']=='replace' and k in f.gaps and f.paths[k]==q and f.actions[k]==job['old']!=claim['graph']['nodes'][0]['black'],'wrong parent')
    require(len(claims)==1,'direct count')
    prior=read(HOME63/'joint.json')['todo'];todo={}
    for h,v in prior.items():
        p=bytes.fromhex(h)
        if rt(p) not in claims and prefixes[rt(p)].hex() in doc['frontier']:todo[h]=v
    require({rt(bytes.fromhex(h)) for h in todo}=={rt(bytes.fromhex(h)) for h in doc['frontier']},'plan coverage')
    joint=dict(base=HASH63,profile=ident8(),labels=['joint-issued'],inputs=[],summary=[],todo=todo)
    if not (HOME64/'joint.json').exists():
        repair51.receipt(claims,'joint-issued')
        atomic(HOME64/'joint.json',joint)
    require(joint==read(HOME64/'joint.json') and [x['proofs'][0] for x in pack(str(HOME64/'joint-issued'))]==list(claims.values()),'receipt changed')
    return doc
def install64(f):
    doc=inputs64(f)
    old=set(f.ready)
    for job in doc['attached']:
        q=bytes.fromhex(job['p']);k=rt(q)
        require(k not in f.trees,'duplicate')
        f.trees[k]=V.from_json(job['claim']['graph'])
    f.propagate()
    require(old<=set(f.ready) and {f.paths[k].hex() for k in f.bypassed}==set(doc['stats']['bypassed']),'coverage')
    require(sorted(p.hex() for p in f.frontier())==doc['frontier'] and report8(f)['rows']==doc['pressure']['rows'],'staged trees differ')
    print('INSTALLED',len(f.ready),len(f.gaps),len(f.bypassed),len(doc['frontier']),flush=True)
    return doc
def restore64():
    f=load64(False);use(f,DB63);repair51.HOME51=HOME64;seal51.live=live64
    doc=inputs64(f)
    needed={};old=set(f.rank)
    for e in doc['attached']:
        c=e['claim'];g=c['graph'];p=bytes(g['path']);r=required(V,g)
        require(e['p']==p.hex() and c['nodes']==len(g['nodes']) and validate8(g,r,repair8.profile,35).hex()==c['digest'],'claim')
        for h,ws in r.items():
            k=(p[:2].hex(),bytes.fromhex(h))
            require(needed.setdefault(k,ws)==ws,'claim orders conflict')
            if k in f.rank:require(f.rank[k][:8]==ws,'old order mismatch')
    if not DB64.exists():
        tmp=HOME64/'accept.sqlite';copy_db(DB63,tmp)
        with sqlite3.connect(tmp) as db:
            db.execute('attach database ? as source',(STORE64.as_uri()+'?mode=ro',))
            for k,ws in needed.items():
                if k in old:continue
                row=db.execute('SELECT h,a,ord,path,method from source.extra WHERE h=? and a=?',k).fetchone()
                require(row and list(row[2])==ws and rt(row[3])==k,'no rank')
                db.execute('insert into main.extra values(?,?,?,?,?)',row)
            db.commit()
        db.close();tmp.replace(DB64)
    use(f,DB64);supplements(f)
    require(set(f.rank)==old|set(needed) and all(f.rank[k][:8]==v for k,v in needed.items()),'unused ranking')
    print('EXACT ORDERS',len(needed),len(set(needed)-old),flush=True)
    seal51.book=f.rank
    pairs=[(bytes.fromhex(j['p']),V.from_json(j['claim']['graph'])) for j in doc['attached']]
    require(seal51.link_chunk(pairs)==[j['claim'] for j in doc['attached']],'certification')
    return f
def edges(f,dest):
    start=time.monotonic()
    seal51.verify_edges(f);seal51.book=f.rank
    prev=read(S63/'edges.json')['boundary']
    raw=(S63/prev['file']).read_bytes()
    require(sha(raw).hex()==prev['file'].split('.')[0]=='fbe3c8a71a495f49257df4ef234b5b510e2e7c4e755b3077f596d79cd2a87f51','bad baseline edges')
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
    path=HOME64/(mode+'.sqlite')
    require(path.exists(),'absent extension')
    repair8.STORE=seed50.stitch8.STORE=path;supplements(f)
def commit(f,dest,labels):
    locked64();where=HOME64/dest;where.mkdir(exist_ok=True)
    require(not (where/'index.json').exists() and not (where/'delta.json').exists(),'already sealed')
    base={k:f.ready[k] for k in f.maximal};old=set(f.ready)
    previous={rt(p):p for p in f.frontier()}
    doc=install64(f)
    solved={rt(bytes.fromhex(h)) for h in doc['stats']['direct']}
    bypass={rt(bytes.fromhex(h)) for h in doc['stats']['superseded']}
    left={rt(p) for p in f.frontier()}
    require(not solved&bypass and left==set(previous)-solved-bypass,'unexpected difference')
    switches={j['p']:j['claim']['graph']['nodes'][0]['black'] for j in doc['attached'] if j['kind']=='replace'}
    stage=[];offset=None;attached=[];promoted={}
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
    m=dict(profile=ident8(),previous=HASH63,parents=len(f.ready),open=len(f.gaps),roots=len(f.maximal),
       missing=len(left),bypassed=len(f.bypassed),discarded=sorted(f.paths[k].hex() for k in f.bypassed),labels=labels,reused=carried,new=len(changed),extra=extra,
       closed=sorted(previous[k].hex() for k in solved),replaced=sorted(previous[k].hex() for k in bypass),
       offset=offset,alternatives=promoted,stage=stage,switches=switches,attached=attached,all4=sorted(seq(f.paths[k]) for k in f.ready if len(f.paths[k])==4))
    print('PROMOTE',len(changed),len(carried),len(f.ready),len(f.gaps),len(left),flush=True)
    f.maximal=changed;publish(f,where,max(1,min(12,len(changed))),balanced=True)
    atomic(where/'delta.json',m);print('SEALED',dest,m['missing'],flush=True)

def supports(dest,m):
    prev=read(S63/'frontier.json')['paths']
    initial={rt(bytes.fromhex(q)):q for q in prev}
    sources={}
    for name in m['labels']:
        found=set()
        for doc in pack(str(HOME64/name)):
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
    atomic(dest/'support.json',dict(profile=ident8(),base=HASH63,labels=sources))
    print('SOURCES',[(name,len(v)) for name,v in sources.items() if v],flush=True)


def run():
    f=restore64()
    doc=read(HOME64/'joint.json');labels=doc['labels']
    root=HOME64/'result'
    if not (root/'delta.json').exists():commit(f,'result',labels)
    meta=read(root/'delta.json')
    require(meta['labels']==labels and meta['previous']==HASH63,'bad publication')
    supports(root,meta)
    atomic(HOME64/'sealed-result.json',dict(release='result',base=HASH63,sha256=sha((root/'delta.json').read_bytes()).hex()))
    print('END RELEASE',meta['parents'],meta['open'],meta['missing'],len(meta['all4']),flush=True)
if __name__=='__main__':run()


