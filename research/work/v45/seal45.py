"""Combine and commit a full 214-response local certificate. Re-run fresh referees across disjoint children."""
from hard45 import *
def restore(p,t):
    if 'subs' not in t:return t
    a=p+bytes([t['black']]);kids=t['subs']
    order=sorted(sorted(map(int,kids)),key=lambda w:V.rate(w,a),reverse=True)
    return dict(t,subs={str(w):restore(a+bytes([w]),kids[str(w)]) for w in order})
def gather():
    src=donors();info=read(HOME/'original.json')
    require(info['source']==sha(js(src).encode()).hex(),'donor hash')
    table={}
    for w in sorted(set(range(225))-set(AFTER)):
        key=str(w);path=AFTER+bytes([w])
        if key in src:
            t=src[key];n=info['checks'][co(w)];dg=None;mode='ranked'
        elif (PROVEN/(key+'.json')).exists():
            record=read(PROVEN/(key+'.json'));require(record['verified'],'unchecked')
            rec=read(HOME/(key+'.json'));data=(HOME/(key+'.json.gz')).read_bytes()
            require(sha(data).hex()==record['source']==rec['sha256'],'wrong compact source')
            t=json.loads(gzip.decompress(data));n=record['nodes'];dg=record['graph'];mode='transfer'
        else:
            f=BRIDGE if read(BRIDGE/(key+'.json'))['proved'] else TARGET
            rec=read(f/(key+'.json'));data=(f/(key+'.json.gz')).read_bytes()
            require(rec['proved'] and sha(data).hex()==rec['sha256'],'unverified branch')
            t=json.loads(gzip.decompress(data));n=rec['nodes'];dg=rec['graph'];mode=f.name
        if mode=='hard':t=restore(path,t)
        g=compile_doc(path,t);h=sha(cl.js(g)).hex()
        require(len(g['nodes'])==n and (not dg or dg==h),'changed subtree')
        table[key]=dict(white=co(w),nodes=n,mode=mode,sha256=h)
        src[key]=t
    return dict(black=BLACK,groups=[],subs=src),table
def certify(w):
    require(running(),'stop')
    part=compile_doc(AFTER+bytes([w]),compact['subs'][str(w)])
    h=sha(cl.js(part)).hex()
    require(h==ledger[str(w)]['sha256'],'different input')
    n=cl.verify(part,True)
    require(n==ledger[str(w)]['nodes'],'count')
    return w,n,h
def publish():
    global compact,ledger
    compact,ledger=gather()
    doc=compile_doc(BASE,compact)
    require(len(doc['nodes'][0]['white'])==214 and doc['nodes'][0]['black']==BLACK,'children')
    n=cl.verify(doc,False)
    require(n==1+sum(t['nodes'] for t in ledger.values()),'root size')
    for i in (0,next(j for j,z in enumerate(doc['nodes']) if j and 'white' in z)):
        ws=doc['nodes'][i]['white'];key=next(iter(ws));old=ws.pop(key)
        try:cl.verify(doc,False)
        except ValueError as exc:require(str(exc)=='incomplete White','negative test')
        else:raise RuntimeError('omitted White accepted')
        ws[key]=old
    pins=V.proof_pins(True);r=Referee()
    try:
        require(reachable(BASE,r,pins) and V.in_area(BLACK,BASE),'prefix')
        require(not pins.get(board(BASE)) or pins[board(BASE)][0]==BLACK,'pin')
        rs=check_action(r,BASE,BLACK)
        require(rs and set(rs)==set(range(226))-set(AFTER),'White legal replies')
    finally:r.close()
    raw=cl.js(doc);blob=gzip.compress(raw,compresslevel=5,mtime=0)
    name=sha(blob).hex()+'.json.gz'
    tmp=A/'pending.gz';tmp.write_bytes(blob);tmp.replace(A/name)
    machine=dict(path=seq(BASE),black=co(BLACK),root=list(BASE),nodes=n,cap=35,pass_allowed=False,
        file=name,digest=sha(raw).hex(),coverage=ledger,mode_counts=dict(collections.Counter(x['mode'] for x in ledger.values())),
        source_rechecked=True,negative_tests=2,judge=spec(4,35)['scope']['referee'])
    compact_path=A/'puyue-compact.json.gz'
    archive=gzip.compress(json.dumps(compact,separators=(',',':')).encode(),mtime=0)
    compact_path.write_bytes(archive)
    require(sha(cl.js(compile_doc(BASE,json.loads(gzip.decompress(archive))))).hex()==machine['digest'],'round trip')
    machine.update(compact=sha(archive).hex())
    atomic(A/'puyue.json',machine)
    print('STRUCTURE',n,len(ledger),name,machine['mode_counts'],flush=True)
    require(json.loads(gzip.decompress((A/name).read_bytes()))==doc,'write')
    ordered=sorted(map(int,ledger),key=lambda w:-ledger[str(w)]['nodes'])
    start=time.monotonic();out={}
    with mp.get_context('fork').Pool(4) as pool:
        for w,nodes,h in pool.imap_unordered(certify,ordered,chunksize=1):
            out[w]=dict(nodes=nodes,digest=h)
            if len(out)%16==0:
                print('RECHECK',len(out),sum(e['nodes'] for e in out.values()),round(time.monotonic()-start,2),flush=True)
    require(len(out)==214 and 1+sum(e['nodes'] for e in out.values())==n,'missing branch')
    atomic(A/'recheck.json',dict(children=out,root_verified=True,digest=machine['digest'],nodes=n,seconds=time.monotonic()-start))
    print('CHECKED',n,'all',len(out),'nonpass continuations',flush=True)
if __name__=='__main__':
    with (A/'seal.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(running() and not (A/'recheck.json').exists(),'state');publish()

