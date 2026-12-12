"""Fill single missing White obligations by borrowing a Black action and proving ALL replies.
Separate from the live ranked database. Revalidate the newly joined parents in their entirety."""
from graph43 import *
import closure43 as A,coverage as C,rescue,gzip,fcntl
def add_lines(nodes,branches,groups):
    for t,m in groups:
        for w in points(int(m,16)):
            require(str(w) not in branches,'overlap')
            branches[str(w)]=len(nodes)
            nodes.append(dict(vcf=list(t)))
def main(limit=150):
    f=Y/'snapshot.sqlite3';summary=read(Y/'closure.json')
    require(summary['snapshot']==sha(f.read_bytes()).hex(),'snapshot')
    d=sqlite3.connect(f.as_uri()+'?immutable=1&mode=ro',uri=True)
    prof=sha(js(spec(4,35)).encode());closed={bytes.fromhex(h) for h in summary['profiles']['4']['ids']}
    ws={h:(pos,k,json.loads(data),p) for h,pos,k,data,p in d.execute("""select w.id,w.pos,w.kind,w.data,p.sample
         from witness w join position p on p.id=w.pos where w.profile=? and w.verified=1""",(prof,))}
    zones={k:(integer(e),integer(m),raw) for k,e,m,raw in d.execute('select pos,exclude,missing,lines from zone where profile=?',(prof,))}
    d.close()
    require(closed<=set(ws),'scope')
    ready=closed|{h for h,z in ws.items() if z[1] in ('terminal','vcf')}
    todo={}
    for h,(key,kind,z,p) in ws.items():
        if kind!='and':continue
        if any(bytes.fromhex(g) not in ready for g in z['children'].values()):continue
        a=p+bytes([z['black']]);k=sha(board(a))
        if k not in zones:continue
        excluded,m,raw=zones[k]
        if m.bit_count()==1 and excluded==bits(z['order']):todo.setdefault(k,[]).append(h)
    def assemble(h,root,w,b,groups):
        nodes=[];seen={}
        def walk(h,q):
            if h in seen:return seen[h]
            key,kind,z,_=ws[h];require(key==sha(board(q)),'position')
            idx=len(nodes);seen[h]=idx;nodes.append(None)
            if kind!='and':nodes[idx]=z;return idx
            a=q+bytes([z['black']]);k=sha(board(a))
            branches={v:walk(bytes.fromhex(ch),a+bytes([int(v)])) for v,ch in z['children'].items()}
            excluded,m,raw=zones[k]
            require(excluded==bits(z['order']) and (not m or (idx==0 and m==1<<w)),'wrong missing')
            add_lines(nodes,branches,json.loads(zlib.decompress(raw)))
            if idx==0:
                branches[str(w)]=len(nodes)
                if groups is None:nodes.append(dict(black=b,terminal='B five'))
                else:
                    sub={};nodes.append(dict(black=b,white=sub))
                    add_lines(nodes,sub,groups)
            nodes[idx]=dict(black=z['black'],white=branches)
            return idx
        walk(h,root)
        return dict(path=list(root),nodes=nodes,cap=35,from_witness=h.hex(),added_white=w,
                    scope='all empty White intersections from the stated position, no pass')
    t=time.monotonic();C.init();out=[];stats=collections.Counter();open_rows=[]
    def fill(k,parents):
        h=parents[0];_,_,z,p=ws[h];a=p+bytes([z['black']]);w=next(points(zones[k][1]))
        q=a+bytes([w])
        if len(q)+1>35:return
        options={}
        for i in parents:
            for child in ws[i][2]['children'].values():
                key,kind,s,_=ws[bytes.fromhex(child)]
                b=V.rootmove(s);ls=options.setdefault(b,[])
                if kind=='and':
                    for h2 in s['children'].values():
                        _,k2,o,_=ws[bytes.fromhex(h2)]
                        if k2=='vcf':ls.append(o['vcf'])
                        if k2=='terminal':ls.append([o['black']])
        for b,lines in options.items():
            if not room() or time.monotonic()-t>=limit:break
            if b in q or not V.in_area(b,q) or (C.pins.get(board(q)) and C.pins[board(q)][0]!=b):continue
            replies=check_action(C.judge,q,b);stats['attempts']+=1
            if replies is None:continue
            groups=None
            if replies:
                if len(q)+3>35:continue
                after=q+bytes([b]);lines+=[[x] for x in V.fives(after)]
                z2=rescue.rescue(C.cover(dict(path=after.hex(),order=[],lines=lines)))
                if int(z2['missing'],16):continue
                groups=z2['hits']
            doc=assemble(h,p,w,b,groups)
            n=A.verify(doc,True)
            out.append(doc);stats['resolved']+=1;stats['rechecked_nodes']+=n
            return True
        return False
    try:
        targets=sorted(todo,key=lambda k:(-len(ws[todo[k][0]][3]),k))
        for i,k in enumerate(targets):
            if not room() or time.monotonic()-t>=limit:break
            if not fill(k,todo[k]):open_rows.append(k.hex())
            stats['tested']+=1
            if i%20==19:print(i+1,dict(stats),flush=True)
        archive=gzip.compress(A.js(out),mtime=0);tmp=Y/'repair.incoming'
        tmp.write_bytes(archive);tmp.replace(Y/'repair.json.gz')
        note=dict(snapshot=summary['snapshot'],eligible=len(targets),stats=dict(stats),unresolved=open_rows,
                  deferred=[k.hex() for k in targets[stats['tested']:]],archive=sha(archive).hex(),elapsed=round(time.monotonic()-t,3))
        atomic(Y/'repair.json',note)
        print('DONE',len(targets),dict(stats),note['elapsed'],flush=True)
    finally:C.judge.close()
if __name__=='__main__':
    with (Y/'repair.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()
