"""Export a resumable AND/OR graph of certificate obligations from a ranked seed."""
from batch46 import *
from replay43 import validate
def ready():
    x=read(OUT/'batch.json')
    require(x['ok'] and x['source']==sha((OUT/'discover').read_bytes()).hex() and live(),'batch qualification')
def absent():
    return [m for m in range(225) if m not in P7 and not (PROOFS/(str(m)+'.json')).exists()]
def frozen():
    source=read(A/'ladder.json')['proofs'][-1]
    require(validate(source['graph'],source['ranks'],bytes.fromhex(source['profile']),35).hex()==source['digest'],'wrong proof')
    return source['graph']['nodes']
def expand(w):
    q=P7+bytes([w]);b=Batch();rows={};stats=collections.Counter()
    def visit(p,i):
        k=board(p).hex()
        if k in rows:return rows[k]['solved']
        t=g[i]
        row=rows[k]=dict(p=p.hex(),solved=False)
        if 'white' not in t:
            row.update(leaf=t,solved=True);stats['leaf']+=1;return True
        a=p+bytes([t['black']]);order=t['white']
        hints=[g[j]['vcf'] for j in order.values() if 'vcf' in g[j]]
        result=b.block(a,hints+offers(a))
        require(result is not None,'ranked branch has counter')
        groups,gaps=result
        children={};holes=[]
        for m in gaps:
            sub=a+bytes([m]);child=order.get(str(m))
            if child is not None:
                children[str(m)]=board(sub).hex()
                visit(sub,child)
            else:holes.append(m)
        ok=not holes and all(rows[c]['solved'] for c in children.values())
        row.update(black=t['black'],groups=groups,needs=gaps,children=children,extra=holes,solved=ok)
        stats['decisions']+=1;stats['complete']+=int(ok);stats['extra']+=len(holes)
        return ok
    try:
        start=time.monotonic();v=visit(q,g[0]['white'][str(w)])
        gaps=[dict(after=seq(bytes.fromhex(x['p'])+bytes([x['black']])),missing=list(map(co,x['extra']))) for x in rows.values() if x.get('extra')]
        obj=dict(w=w,after=seq(q),root=board(q).hex(),rows=rows,stats=dict(stats),scan=dict(b.count),solved=v,gaps=gaps,seconds=time.monotonic()-start)
        file=folder/(str(w)+'.json.gz')
        raw=pack(obj,file)
        atomic(folder/(str(w)+'.json'),dict(w=w,solved=v,sha256=raw,stats=dict(stats),gaps=gaps,seconds=obj['seconds']))
        print('LIFT',co(w),dict(stats),dict(b.count),v,round(obj['seconds'],2),flush=True)
    finally:b.close()
if __name__=='__main__':
    ready()
    folder=OUT/'rank';folder.mkdir(exist_ok=False)
    g=frozen()
    with mp.get_context('fork').Pool(2,maxtasksperchild=1) as pool:pool.map(expand,moves('H7 G8'),chunksize=1)
    print('END')
