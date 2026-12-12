"""Authenticated v65 -> v67 transition. Include only the new J7 strategy and its required ranks."""
from renew67 import *
import publish50,sqlite3
OUT67=D67/'order.sqlite'
DEST=D67/'patch'
PATH=bytes.fromhex('70616281')
DIGEST='62e8f5f948162e6dcddf09e7b17bf4885f730eefdff14507d6c63f036220622a'
def setup():
    guard()
    f=resume65()
    for i in range(180):
        if (D67/'ready.json').exists():break
        guard();time.sleep(1)
    require(read(D67/'ready.json')['parent']==DIGEST and read(D67/'ready.json')['verified']==sha((D67/'verification.json').read_bytes()).hex(),'unverified')
    rec=read(D67/'final-J7.json')
    c=rec['claim'];g=c['graph'];p=bytes(g['path']);reg=required(V,g)
    require(p==PATH and len(g['nodes'])==c['nodes']==5736 and validate8(g,reg,repair8.profile,35).hex()==c['digest']==DIGEST,'bad claim')
    require(rec['p']==p.hex() and not rec['left'] and rec['b']==113 and rec['ws']==g['nodes'][0]['order'] and g['nodes'][0]['black']==113,'wrong strategy')
    need={(p[:2].hex(),bytes.fromhex(h)):ws for h,ws in reg.items()}
    prior=set(f.rank)
    if not OUT67.exists():
        tmp=D67/'accept.sqlite'
        copy_db(OUT65,tmp)
        with sqlite3.connect(tmp) as db:
            db.execute('attach database ? as source',(DB67.as_uri()+'?mode=ro',))
            for k,ws in need.items():
                if k in prior:continue
                row=db.execute('SELECT h,a,ord,path,method from source.extra WHERE h=? AND a=?',k).fetchone()
                require(row and list(row[2])==ws and rt(row[3])==k,'rank not found')
                db.execute('insert into main.extra values(?,?,?,?,?)',row)
            db.commit()
        db.close();tmp.replace(OUT67)
    attach65(f,OUT67);supplements(f);seal51.live=ok
    require(set(f.rank)==prior|set(need) and all(f.rank[k][:8]==v for k,v in need.items()),'unbound rank')
    print('RANKS',len(need),len(set(need)-prior),flush=True)
    require(seal(c,f)==c,'replay failed')
    return f,c
def install(f,c):
    prior={rt(p):p for p in f.frontier()};orig=set(f.ready)
    require(len(prior)==109 and len(orig)==39813 and f.actions[rt(PATH)]==81 and rt(PATH) in f.gaps,'starting state')
    switches,_=publish50.merge(f,{PATH:c})
    require(switches=={PATH.hex():dict(old=81,new=113)},'wrong action')
    after={rt(p) for p in f.frontier()};exited=set(prior)-after
    require(after<=set(prior) and set(f.ready)==orig|{rt(PATH)} and len(exited)==6 and all(prior[k].startswith(PATH+bytes([81])) for k in exited),'unexpected coverage')
    require(len(f.bypassed)==1 and len(f.gaps)==58 and len(after)==103,'unexpected residual set')
    require(V.plan_json(PATH,f.ready[rt(PATH)])==c['graph'],'altered parent')
    print('VERIFIED SWITCH',len(f.ready),len(f.gaps),len(after),flush=True)
    return sorted(prior[k].hex() for k in exited)
def edges(f,dest):
    start=time.monotonic()
    seal51.verify_edges(f);seal51.book=f.rank
    prev=read(S65/'edges.json')['boundary']
    raw=(S65/prev['file']).read_bytes()
    require(sha(raw).hex()==prev['file'].split('.')[0]=='83d977ec206551b123c62f7b91d86ec0e04c6087ff38f321fe78a9027360b367','bad baseline edges')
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

def commit():
    f,c=setup();guard();where=DEST
    if (D67/'sealed-result.json').exists():return
    before={k:f.ready[k] for k in f.maximal}
    retired=install(f,c)
    where.mkdir(exist_ok=True)
    extra=supplements(f,where/'extra.json')
    report=report8(f);atomic(where/'pressure.json',report);atomic(where/'parent-paths.json',[f.paths[k].hex() for k in f.ready])
    atomic(where/'next.json',dict(profile=ident8(),groups=impacts(f)))
    cover=cover_actual(f);atomic(where/'coverage.json',cover)
    edges(f,where)
    carried=[];changed=[];profile=bytes.fromhex(ident8())
    for k in f.maximal:
        p=f.paths[k]
        if k in before and (before[k] is f.ready[k] or before[k]==f.ready[k]):
            g=V.plan_json(p,before[k]);carried.append(validate8(g,required(V,g),profile,35).hex())
        else:changed.append(k)
    require(len(set(carried))==len(carried)==len(before) and changed==[rt(PATH)],'unexpected roots')
    m=dict(profile=ident8(),previous=HASH65,parents=len(f.ready),open=len(f.gaps),roots=len(f.maximal),
       missing=len(f.frontier()),bypassed=len(f.bypassed),discarded=sorted(f.paths[k].hex() for k in f.bypassed),labels=[],reused=carried,new=len(changed),extra=extra,
       closed=[],replaced=retired,offset=None,alternatives={},stage=[],switches={PATH.hex():113},attached=[PATH.hex()],all4=sorted(seq(f.paths[k]) for k in f.ready if len(f.paths[k])==4))
    require(len(m['all4'])==30,'inconsistent white 4')
    print('PROMOTE',len(changed),len(carried),len(f.ready),len(f.gaps),m['missing'],flush=True)
    f.maximal=changed
    if not (where/'index.json').exists():publish(f,where,1,balanced=True)
    index=read(where/'index.json')
    require(index['nodes']==5736 and index['roots']==1,'bad publication')
    packed=readpart(where,index['parts'][0])
    require(len(packed)==1 and packed[0]['digest']==c['digest'] and packed[0]['graph']==c['graph'],'different receipt')
    atomic(where/'support.json',dict(profile=ident8(),base=HASH65,labels={},attached={PATH.hex():DIGEST}))
    atomic(where/'delta.json',m);guard()
    atomic(D67/'sealed-result.json',dict(release='patch',base=HASH65,sha256=sha((where/'delta.json').read_bytes()).hex()))
    print('SEALED',m['parents'],m['missing'],flush=True)
def readpart(folder,m):
    raw=(folder/m['file']).read_bytes();require(sha(raw).hex()==m['file'].split('.')[0],'invalid hash')
    return json.loads(gzip.decompress(raw))
def activate():
    f,c=setup();guard();s=read(D67/'sealed-result.json');m=read(DEST/'delta.json')
    require(s==dict(release='patch',base=HASH65,sha256=sha((DEST/'delta.json').read_bytes()).hex()),'seal mismatch')
    require(install(f,c)==m['replaced'],'changed obligations')
    require(cover_actual(f)==read(DEST/'coverage.json') and report8(f)['rows']==read(DEST/'pressure.json')['rows'],'pressure changed')
    require(obligations(f)==read(DEST/'edges.json')['open'] and [q.hex() for q in f.frontier()]==read(DEST/'frontier.json')['paths'],'boundary mismatch')
    require(len(f.ready)==m['parents'] and len(f.gaps)==m['open'] and len(f.maximal)==m['roots'],'scope')
    part=readpart(DEST,read(DEST/'index.json')['parts'][0])
    require(part[0]['graph']==c['graph'] and part[0]['digest']==DIGEST,'replacement')
    if not (D67/'current.json').exists():atomic(D67/'current.json',s)
    require(read(D67/'current.json')==s,'other activation')
    state=read(import47.driver.STATE)
    print('ACTIVATED',s,state['state'],state['round'],flush=True)
if __name__=='__main__':
    if 'activate' in sys.argv:activate()
    else:commit()
