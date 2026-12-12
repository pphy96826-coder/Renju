"""Audit every parent-to-child connection, including proved siblings below open parents."""
from state51 import *
import multiprocessing as mp,gzip,json
def verify_edges(f):
    r=Referee();pins=V.proof_pins(True)
    try:
        for k in sorted(f.gaps):
            p=f.paths[k];b=f.actions[k];a=p+bytes([b])
            require(reachable8(p,r,pins) and V.in_area(b,p) and (board(p) not in pins or pins[board(p)][0]==b),'prefix '+seq(p))
            legal=check_action(r,p,b)
            require(legal and len(f.rank[rt(a)])==8 and all(w in legal and V.in_area(w,a) for w in f.rank[rt(a)]),'unplayable '+seq(p))
    finally:r.close()
def link_chunk(items):
    r=Referee();pins=V.proof_pins(True);acc=[]
    try:
        for q,t in items:
            require(live(),'stopped')
            g=V.plan_json(q,t);reg=required(V,g)
            require(all(book[(q[:2].hex(),bytes.fromhex(k))][:8]==ws for k,ws in reg.items()),'invalid link')
            n=verify(r,q,g,8,reg,pins,35);d=validate8(g,reg,repair8.profile,35).hex()
            acc.append(dict(graph=g,nodes=n,digest=d))
        return acc
    finally:r.close()
def edges(f,dest):
    global book
    verify_edges(f);book=f.rank
    start=time.monotonic();b=boundary(f);jobs=[b[k] for k in sorted(b)]
    with mp.get_context('fork').Pool(8,maxtasksperchild=10) as pool:
        out=[r for rows in pool.map(link_chunk,[jobs[i:i+21] for i in range(0,len(jobs),21)],chunksize=1) for r in rows]
    blob=gzip.compress(js(out).encode(),compresslevel=4,mtime=0)
    name=sha(blob).hex()+'.json.gz';(dest/name).write_bytes(blob)
    rec=dict(file=name,count=len(out),nodes=sum(x['nodes'] for x in out),seconds=time.monotonic()-start)
    atomic(dest/'edges.json',dict(profile=ident8(),open=obligations(f),boundary=rec))
    print('EXPLICIT',len(f.gaps),rec,flush=True)
def apply(f,labels):
    guard();before=set(f.ready);allowed=set(map(rt,f.frontier()))
    old=f.trees;f.trees=dict(old)
    load50(f,[str(HOME51/s) for s in labels])
    chosen={k:f.trees[k] for k in allowed if k in f.trees}
    f.trees=old;f.trees.update(chosen);f.propagate()
    require(set(map(rt,f.frontier()))==allowed-set(chosen) and before<=set(f.ready),'hole accounting')
    print('JOIN',len(chosen),len(f.ready)-len(before),len(f.gaps),len(f.frontier()),flush=True)
    return chosen
def promote(f,stage):
    # Only a fully checked new White-4 strategy may displace a Black-5 choice.
    rows,_=validate_stage(f,[str(HOME51/stage)])
    docs={p:d for p,d in rows.items() if len(p)==4}
    require(all(rt(q) in f.gaps and rt(q[0:2]) in f.gaps for q in docs),'already sealed')
    switches,_=merge(f,docs)
    return switches,sorted(q.hex() for q in docs)
def cover_actual(f):
    # Serialization merges identical boards inside each proof. A previously
    # reachable suffix can disappear if a different winning move is seen first.
    # Base retention on the serialized DAG, never on abstract child edges alone.
    seen=set()
    def include(k):
        p=f.paths[k];g=V.plan_json(p,f.ready[k]);used=set()
        def visit(q,i):
            if i in used:return
            used.add(i);z=g['nodes'][i]
            if 'white' not in z:return
            key=rt(q)
            if key in f.paths:
                require(key in f.ready,'unregistered reachable parent '+seq(q))
                seen.add(key)
            for w,j in z['white'].items():visit(q+bytes([z['black'],int(w)]),j)
        visit(p,0)
    for k in f.maximal:include(k)
    missing=sorted(set(f.ready)-seen,key=lambda k:(len(f.paths[k]),f.paths[k]))
    extra=[]
    for k in missing:
        if k not in seen:
            require(k not in f.maximal,'impossible root')
            f.maximal.append(k);include(k);extra.append(f.paths[k].hex())
    print('RETAINED',len(missing),len(extra),flush=True)
    require(seen==set(f.ready),'incomplete graph coverage')
    return dict(missing=[f.paths[k].hex() for k in missing],supplementary=extra)
def seal(f,dest,labels,stage=None,offset=None):
    guard();where=HOME51/dest;where.mkdir(exist_ok=True)
    require(not (where/'index.json').exists() and not (where/'delta.json').exists(),'sealed')
    base={k:f.ready[k] for k in f.maximal};old=set(f.ready)
    previous={rt(p):p for p in f.frontier()}
    solved=apply(f,labels)
    switches,attached=({},[])
    for part in ([stage] if isinstance(stage,str) else stage or []):
        changes,heads=promote(f,part)
        require(not set(heads)&set(attached),'duplicate branch')
        switches.update(changes);attached.extend(heads)
    promoted={};displaced=set()
    if offset:
        from offset51 import replace_internal
        promoted,displaced=replace_internal(f,offset)
        print('ALTERNATIVES',len(promoted),len(displaced),flush=True)
    require(old<=set(f.ready),'changed old coverage')
    left={rt(p) for p in f.frontier()};require(left<=set(previous),'unexpected new open boards')
    bypass=set(previous)-set(solved)-left
    require(all(previous[k][:4].hex() in attached or k in displaced for k in bypass),'unjustified replacement')
    extra=supplements(f,where/'extra.json')
    report=report8(f);atomic(where/'pressure.json',report);atomic(where/'parent-paths.json',[f.paths[k].hex() for k in f.ready])
    atomic(where/'next.json',dict(profile=ident8(),groups=impacts(f)))
    cover=cover_actual(f);atomic(where/'coverage.json',cover)
    edges(f,where)
    carried=[];changed=[];profile=bytes.fromhex(ident8())
    for k in f.maximal:
        p=f.paths[k]
        if k in base and V.plan_json(p,base[k])==V.plan_json(p,f.ready[k]):
            g=V.plan_json(p,base[k]);carried.append(validate8(g,required(V,g),profile,35).hex())
        else:changed.append(k)
    require(len(set(carried))==len(carried) and changed,'bad delta')
    m=dict(profile=ident8(),previous=SNAP,parents=len(f.ready),open=len(f.gaps),roots=len(f.maximal),
       missing=len(left),bypassed=len(f.bypassed),labels=labels,reused=carried,new=len(changed),extra=extra,
       closed=sorted(previous[k].hex() for k in solved),replaced=sorted(previous[k].hex() for k in bypass),
       offset=offset,alternatives=promoted,stage=stage,switches=switches,attached=attached,all4=sorted(seq(f.paths[k]) for k in f.ready if len(f.paths[k])==4))
    print('PROMOTE',len(changed),len(carried),len(f.ready),len(f.gaps),len(left),flush=True)
    f.maximal=changed;publish(f,where,min(12,len(changed)),balanced=True)
    atomic(where/'delta.json',m);print('SEALED',dest,m['missing'],flush=True)
if __name__=='__main__':
    f=fast51();record=read(HOME51/'family.json')
    source=record['labels']
    if sys.argv[1]=='check1b':source=record['labels'][:5]
    seal(f,sys.argv[1],source,sys.argv[2] if len(sys.argv)>2 else None)



