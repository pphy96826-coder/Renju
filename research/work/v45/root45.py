"""Check all component hashes and root moves, then independently rejudge all leaves and
interior decisions in disjoint pieces. Publish the parent only after full replay."""
from cross45 import *
import catalog45 as cat
def expansion(branch):
    return {k:json.loads(gzip.decompress((A/z['source']).read_bytes())) for k,z in branch['covered'].items()}
def gate():
    checksite()
    pins=V.proof_pins(True);r=Referee()
    try:
        require(len(domain(r))==216,'I6')
        require(reachable(BASE,r,pins) and V.in_area(BLACK,BASE),'I8')
        require(not pins.get(board(BASE)) or pins[board(BASE)][0]==BLACK,'pin')
        require(set(check_action(r,BASE,BLACK))==set(range(226))-set(AFTER),'H6 replies')
    finally:r.close()
def verify_part(arg):
    label,w,n,h=arg
    require(running(),'stopped')
    p,t=parts[label]
    doc=compile_doc(p+bytes([int(w)]),t[w])
    require(sha(cl.js(doc)).hex()==h and cl.verify(doc,True)==n,'digest or count')
    return label,w,n,h
def combine():
    global parts
    start=time.monotonic()
    gate()
    book=cat.build()
    a=book['first'];b=book['nested']
    require(a['missing']==['H7'] and b['complete'] and b['closed']==214,'partial')
    U=expansion(a);L=expansion(b)
    x=read(A/'puyue.json')
    require(x['judge']==spec(4,35)['scope']['referee'],'referee changed')
    parts={'I6':(PRE,U),'H6':(LEFT,L),'I8':(AFTER,U['142']['subs'])}
    checks=[(label,w,d['nodes'],d['digest']) for label,z in [('I6',a),('H6',b)] for w,d in z['covered'].items() if not (label=='I6' and w=='142')]
    checks+=[('I8',w,d['nodes'],d['sha256']) for w,d in x['coverage'].items()]
    require(len(checks)==642 and len(set((i,w) for i,w,_,_ in checks))==642,'split')
    total=3+sum(j[2] for j in checks)
    require(total==2+a['node_sum']+b['node_sum'],'size')
    print('COMPONENTS',len(checks),total,round(time.monotonic()-start,2),flush=True)
    ledger=collections.defaultdict(dict)
    with mp.get_context('fork').Pool(9,maxtasksperchild=55) as pool:
        for i,(label,w,n,h) in enumerate(pool.imap_unordered(verify_part,sorted(checks,key=lambda z:-z[2]),chunksize=1),1):
            ledger[label][w]=dict(nodes=n,digest=h)
            if i%40==0 or i==len(checks):
                atomic(SHELF/'replay-progress.json',dict(replayed=i,total=len(checks),elapsed=time.monotonic()-start))
                print('RECHECK',i,round(time.monotonic()-start,2),flush=True)
    require(all(len(ledger[k])==214 for k in parts),'not complete')
    gate()
    sub=dict(black=LEFT[-1],groups=[],subs=L)
    doc=compile_doc(LEFT[:-1],sub)
    n=cl.verify(doc,False);require(n==b['node_sum']+1,'bad H7')
    data=gzip.compress(json.dumps(sub,separators=(',',':')).encode(),mtime=0)
    tmp=HOUSE/'127.tmp';tmp.write_bytes(data);tmp.replace(HOUSE/'127.json.gz')
    z=dict(w=127,path=seq(LEFT[:-1]),nodes=n,verified=True,first='H6',via='full H7',digest=sha(cl.js(doc)).hex(),sha256=sha(data).hex())
    atomic(HOUSE/'127.json',z);U['127']=sub;del doc
    t=dict(black=PRE[-1],groups=[],subs=U)
    doc=compile_doc(PRE[:-1],t)
    require(cl.verify(doc,False)==total and len(doc['nodes'][0]['white'])==216,'combined replay')
    for loc in (0,doc['nodes'][0]['white']['127']):
        dest=doc['nodes'][loc]['white'];w=next(iter(dest));link=dest.pop(w)
        try:cl.verify(doc,False)
        except ValueError as exc:require(str(exc)=='incomplete White','negative control')
        else:raise RuntimeError('accepted a missing move')
        dest[w]=link
    raw=cl.js(doc);blob=gzip.compress(raw,compresslevel=4,mtime=0)
    name=sha(blob).hex()+'.json.gz'
    (SHELF/name).write_bytes(blob)
    require(gzip.decompress((SHELF/name).read_bytes())==raw,'storage')
    compact=gzip.compress(json.dumps(t,separators=(',',':')).encode(),mtime=0)
    (SHELF/'I6-compact.json.gz').write_bytes(compact)
    obj=dict(after=seq(PRE),nodes=total,h7=n,children=216,split=ledger,file=name,sha256=sha(raw).hex(),compact=sha(compact).hex(),judge=x['judge'],seconds=time.monotonic()-start,cap=35,pass_allowed=False,root_checks=3,negative_tests=2)
    atomic(SHELF/'complete.json',obj)
    print('SEALED',total,n,name,round(time.monotonic()-start,2),flush=True)
if __name__=='__main__':
    with (A/'full.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(running() and not (SHELF/'complete.json').exists(),'scope')
        combine()
