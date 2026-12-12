"""Build verified parents around actual transplanted certificates, preserving all eight White replies."""
from patch60 import *
from collections import Counter,defaultdict
def subdigest(q,t):
    g=V.plan_json(q,t);return validate8(g,required(V,g),repair8.profile,35).hex()
def descend(p,t,results):
    if t[0]!='g':return
    for w,v in t[3].items():
        q=p+bytes([t[1],w])
        if (rt(q),v[0]) in marks:
            h=subdigest(q,v)
            if h in allhash:results.add(h)
        descend(q,v,results)
def loadsource(f):
    roots={};rows=[];alltasks={}
    for label in ['trial-0','trial-3']:
        for x in pack(str(HOME60/label)):
            p=bytes.fromhex(x['path']);alltasks[p]=x
            for proof in x['proofs']:
                g=proof['graph'];q=bytes(g['path']);t=V.from_json(g);req=required(V,g)
                require(q.startswith(p) and validate8(g,req,repair8.profile,35).hex()==proof['digest'],'receipt')
                require(all(f.rank[(q[:2].hex(),bytes.fromhex(h))][:8]==ws for h,ws in req.items()),'ranking')
                require(subdigest(q,t)==proof['digest'],'reconstruction')
                roots[q]=(t,proof['digest'])
    for p,x in alltasks.items():
        for d in x['gaps']:
            a=bytes.fromhex(d['a']);ws=d['ws']
            if f.rank[rt(a)][:8]!=ws:continue
            direct=[a+bytes([v]) for v in ws if a+bytes([v]) in roots]
            if direct:
                rows.append((p,a,d['miss'],direct))
    require(len(roots)==96 and len(rows)==69,'scope mismatch')
    return roots,rows,alltasks
def promote(u,p,b,witness):
    d=u.tryaction(p,b,35-len(p))
    if not d or d.get('terminal'):return
    a=p+bytes([b]);kids={}
    for v in d['ws']:
        q=a+bytes([v]);t=u.lookup(q)
        if not t:
            t=u.visit(q,u.dead,None,[],1)
        if not t:return
        kids[v]=t
    for q in witness:
        require(kids[q[-1]]==roots[q][0],'unexpected transplant')
    return ('g',b,tuple(d['ws']),kids)
class Extend(Focus):
    def solve(self,p,end):
        self.dead=end;return self.visit(p,end,None,[],0)
def one(row):
    origin,a,miss,children=row;p=a[:-1];b=a[-1]
    output=dest/(a.hex()+'.json.gz')
    require(live60(),'STOP')
    if output.exists():return json.loads(gzip.decompress(output.read_bytes()))['metrics']
    with tempfile.TemporaryDirectory(dir=HOME60) as folder:
        u=Extend(folder)
        try:
            start=time.monotonic()
            u.depth=len(p);u.ms=450;u.edges={};u.counts=Counter();u.calls=0;u.visited=set();u.suggest={}
            u.dead=start+(9 if len(miss)<=2 else 5)
            for q in children:u.memo[rt(q)]=roots[q][0]
            old=u.lookup(p)
            t=promote(u,p,b,children)
            doc=None;embedded=set()
            if t:
                doc=u.issue(p,t);recovered=V.from_json(doc['graph']);descend(p,recovered,embedded)
                # DAG serialization may choose a different valid continuation at a transposition.
                # Keep the rejudged graph, but count only matching digests in its actual serialization.
                if not {roots[q][1] for q in children}<=embedded:
                    print('COALESCED',a.hex(),len(children),len(embedded),flush=True)
            metrics=dict(targets=1,solved=int(doc is not None),previous=int(bool(old)),fresh=int(bool(doc) and not old),retained=len(embedded),
                 nodes=doc['nodes'] if doc else 0,black=u.counts['black'],seconds=time.monotonic()-start)
            record=dict(origin=origin.hex(),a=a.hex(),missing=miss,children=[q.hex() for q in children],
                 donor=[roots[q][1] for q in children],proof=doc,verified=sorted(embedded),metrics=metrics)
            tmp=output.with_suffix('.part');tmp.write_bytes(gzip.compress(js(record).encode(),mtime=0));tmp.replace(output)
            return metrics
        finally:u.close()
def main():
    global roots,marks,allhash,dest
    f=restore60();warm(f)
    path=HOME60/'graft.sqlite'
    if not path.exists():copy_db(DB60,path)
    repair8.STORE=seed50.stitch8.STORE=path;supplements(f)
    roots,rows,_=loadsource(f)
    marks={(rt(q),t[0]) for q,(t,h) in roots.items()};allhash={h for t,h in roots.values()}
    dest=HOME60/'graft';dest.mkdir(exist_ok=True)
    rows.sort(key=lambda r:(len(r[2]),-len(r[3]),r[1]))
    require(len({a for p,a,_,__ in rows})==len(rows),'repeated parent')
    start=time.monotonic();totals=Counter()
    atomic(dest/'plan.json',dict(base=HASH59,profile=ident8(),boards=[a.hex() for _,a,_,__ in rows],workers=8))
    with mp.get_context('fork').Pool(8,maxtasksperchild=6) as pool:
        for i,item in enumerate(pool.imap_unordered(one,rows,chunksize=1)):
            totals.update(item)
            if i%8==0:print('GRAFT',totals,flush=True)
    atomic(dest/'summary.json',dict(stats=totals,seconds=time.monotonic()-start))
    print('END GRAFT',totals,time.monotonic()-start,flush=True)
if __name__=='__main__':main()


