"""Issue a single full claim after verifying inclusion of the original fuzzy subtree."""
from pathlib import Path
import sys
HOME61=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME61.parent/'solver-v60'/'src'))
from reload60 import *
S60=HOME60/'result'
DB61=HOME61/'order.sqlite'
HASH60='d80e536dc56fe69978175a5858392a80957e709bc9799662d5a63c605272f6d9'
H='70607e627d716e5f616f8f5d'
DIGEST='70dbebdd1a03f9478b86780fccfd6f12cb222f9e1676057c9ea5a82291da1bcb'
def live61():return live60() and not (HOME61/'STOP').exists()
def locked61():
    locked60()
    require(live61() and read(HOME60/'current.json')['sha256']==HASH60 and sha((S60/'delta.json').read_bytes()).hex()==HASH60,'source')
def loadclaim():
    x=read(HOME60/'top-3.json')['closed'][H];c=x['proof'];p=bytes.fromhex(H);g=c['graph']
    require(x['retained']==[DIGEST] and bytes(g['path'])==p and c['nodes']==2620,'identity')
    items=[i for label in ['trial-0','trial-3'] for row in pack(str(HOME60/label)) if row['path']==H for i in row['proofs'] if i['digest']==DIGEST]
    require(len(items)==1,'original missing')
    item=items[0];q=bytes(item['graph']['path']);t=V.from_json(g)
    for j in range(len(p),len(q),2):
        require(t[0]=='g' and t[1]==q[j] and q[j+1] in t[3],'not on path')
        t=t[3][q[j+1]]
    require(item['nodes']==25 and V.plan_json(q,t)==item['graph'],'not the same proof')
    return c
def restore61():
    locked61();f=resume60()
    if not DB61.exists():
        tmp=HOME61/'new.sqlite';copy_db(DB60,tmp)
        with sqlite3.connect(tmp) as db:
            db.execute('attach database ? as source',((HOME60/'finish.sqlite').as_uri()+'?mode=ro',))
            n=0;c=loadclaim()
            for h,ws in required(V,c['graph']).items():
                k=(H[:4],bytes.fromhex(h))
                if k in f.rank:
                    require(f.rank[k][:8]==ws,'conflict')
                    continue
                row=db.execute('SELECT h,a,ord,path,method from source.extra WHERE h=? and a=?',k).fetchone()
                require(row and list(row[2])==ws and rt(row[3])==k,'binding')
                db.execute('insert into main.extra values(?,?,?,?,?)',row);n+=1
            db.commit()
        db.close();tmp.replace(DB61);print('NEW ORDERS',n,flush=True)
    repair8.STORE=seed50.stitch8.STORE=DB61;supplements(f)
    repair51.HOME51=HOME61;solve50.safe=live61;seal51.live=live61
    return f
def edges(f,dest):
    start=time.monotonic()
    seal51.verify_edges(f);seal51.book=f.rank
    prev=read(S60/'edges.json')['boundary']
    raw=(S60/prev['file']).read_bytes()
    require(sha(raw).hex()==prev['file'].split('.')[0]=='609ae0e476fc60234b05f126efaedccd0c7b3e6cf018a3167c201feeeceecb9f','bad baseline edges')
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
    path=HOME61/(mode+'.sqlite')
    require(path.exists(),'absent extension')
    repair8.STORE=seed50.stitch8.STORE=path;supplements(f)
def commit(f,dest,labels):
    locked61();where=HOME61/dest;where.mkdir(exist_ok=True)
    require(not (where/'index.json').exists() and not (where/'delta.json').exists(),'already sealed')
    base={k:f.ready[k] for k in f.maximal};old=set(f.ready)
    previous={rt(p):p for p in f.frontier()}
    solved=apply(f,[str(HOME61/n) for n in labels])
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
    m=dict(profile=ident8(),previous=HASH60,parents=len(f.ready),open=len(f.gaps),roots=len(f.maximal),
       missing=len(left),bypassed=len(f.bypassed),labels=labels,reused=carried,new=len(changed),extra=extra,
       closed=sorted(previous[k].hex() for k in solved),replaced=sorted(previous[k].hex() for k in bypass),
       offset=offset,alternatives=promoted,stage=stage,switches=switches,attached=attached,all4=sorted(seq(f.paths[k]) for k in f.ready if len(f.paths[k])==4))
    print('PROMOTE',len(changed),len(carried),len(f.ready),len(f.gaps),len(left),flush=True)
    f.maximal=changed;publish(f,where,max(1,min(12,len(changed))),balanced=True)
    atomic(where/'delta.json',m);print('SEALED',dest,m['missing'],flush=True)

def supports(dest,m):
    prev=read(S60/'frontier.json')['paths']
    initial={rt(bytes.fromhex(q)):q for q in prev}
    sources={}
    for name in m['labels']:
        found=set()
        for doc in pack(str(HOME61/name)):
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
    atomic(dest/'support.json',dict(profile=ident8(),base=HASH60,labels=sources))
    print('SOURCES',[(name,len(v)) for name,v in sources.items() if v],flush=True)

def run():
    dest='result'
    f=restore61()
    c=loadclaim();p=bytes.fromhex(H)
    require(p in f.frontier() and f.rank[rt(p[:-1])][7]==p[-1],'not rank eight')
    with tempfile.TemporaryDirectory(dir=HOME61) as td:
        u=Local8(td);u.counts=Counter()
        try:reissued=u.issue(p,V.from_json(c['graph']))
        finally:u.close()
    require(reissued==c,'referee replay changed')
    repair51.receipt({rt(p):c},'joint-issued')
    atomic(HOME61/'joint.json',dict(base=HASH60,profile=ident8(),labels=['joint-issued'],source=DIGEST,target=H,digest=c['digest'],
        todo={k:v for k,v in read(HOME60/'joint.json')['todo'].items() if k!=H}))
    print('VERIFIED INCLUSION',H,c['digest'],flush=True)
    refs=read(HOME61/'joint.json')
    require(refs['base']==HASH60 and refs['profile']==ident8(),'source')
    labels=refs['labels']
    require(labels==['joint-issued'],'wrong input')
    root=HOME61/dest
    if not (root/'delta.json').exists():commit(f,dest,labels)
    doc=read(root/'delta.json')
    require(doc['labels']==labels and doc['previous']==HASH60,'bad publication')
    supports(root,doc)
    atomic(HOME61/('sealed-'+dest+'.json'),dict(release=dest,base=HASH60,sha256=sha((root/'delta.json').read_bytes()).hex()))
    print('END RELEASE',dest,doc['parents'],doc['open'],doc['missing'],len(doc['all4']),flush=True)
if __name__=='__main__':run()





