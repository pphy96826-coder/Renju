"""Serialize core receipts and keep alternate attacks as a disjoint set of OR branches."""
from seal53 import *
def configuration(final):
    guard53()
    names=['replay']+read(HOME53/'paired.json')['labels']
    required={}
    for file in ['stitch','six-progress','anchor']:
        d=read(HOME53/(file+'.json'))
        require(d['base']==HASH52 and d['profile']==ident8(),'lineage')
        names+=d['labels'];required[file]=d['labels'][-1]
    if (HOME53/'quick/summary.json').exists():names.append('quick')
    parts=[read(HOME53/(s+'.json'))['stage'] for s in ('center','north','carry')]
    if final:
        require(len(names)==len(set(names)) and 'quick' in names and all((HOME53/f).read_text().find(tag)>=0 for f,tag in [
            ('quick53.log','DONE QUICK'),('roots53.log','END SIX'),('salvage53.log','END STITCH'),('anchor53.log','END ANCHOR'),
            ('base53.log','END CARRY'),('wings53.log','END center'),('north.log','END north')]),'running batch')
    print('INPUT',parts,required,len(names),flush=True)
    return names,parts
def supports(dest,m):
    prev=read(S52/'frontier.json')['paths']
    initial={rt(bytes.fromhex(q)):q for q in prev}
    sources={}
    for name in m['labels']:
        found=set()
        for doc in pack(str(HOME53/name)):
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
    atomic(dest/'support.json',dict(profile=ident8(),base=HASH52,labels=sources))
    print('SOURCES',[(name,len(v)) for name,v in sources.items() if v],flush=True)
def alternate(out,dest,parts):
    proposals=read(HOME53/'preview.json')
    require(proposals['profile']==ident8() and proposals['base']==HASH52,'unbound preview')
    where=out/'alternate-proofs';where.mkdir(exist_ok=True)
    main={bytes.fromhex(x['path']):x['b'] for x in read(dest/'edges.json')['open'] if len(x['path'])==8}
    # Reuse newly proved White-6 children even when the surrounding Black-5
    # proposal is incomplete. Never use them across different move prefixes here.
    additional={}
    for s in parts:
        for row in json.loads(gzip.decompress((HOME53/s/'proved.json.gz').read_bytes())):
            p=bytes(row['graph']['path'])
            if len(p)==6:additional[p]=row
    rows=[]
    for x in proposals['rows']:
        p=bytes(x['p']);b=x['b'];a=p+bytes([b])
        if p not in main or b==main[p]:continue
        raw=(HOME53/x['file']).read_bytes()
        require(sha(raw).hex()==Path(x['file']).name.split('.')[0],'preview digest')
        docs={bytes(row['graph']['path']):row for row in json.loads(gzip.decompress(raw))}
        require(all(q[:-1]==a for q in docs),'foreign preview')
        for w in x['ws']:
            q=a+bytes([w])
            if q in additional:docs[q]=additional[q]
        solved=[w for w in x['ws'] if a+bytes([w]) in docs]
        if not solved:continue
        require(len(solved)==len(docs) and len(solved)<8,'new full strategy requires promotion')
        blob=gzip.compress(js([docs[a+bytes([w])] for w in solved]).encode(),compresslevel=5,mtime=0)
        key=sha(blob).hex()+'.json.gz';(where/key).write_bytes(blob)
        rows.append(dict(p=list(p),b=b,ws=x['ws'],solved=solved,file='alternate-proofs/'+key))
    rows.sort(key=lambda r:(r['p'],-len(r['solved']),r['b']))
    atomic(out/'alternates.json',rows)
    print('ALTERNATES',len(rows),Counter(len(x['solved']) for x in rows),sum(len(x['solved']) for x in rows),flush=True)
def run(dest):
    root=HOME53/dest;names,parts=configuration(dest=='result')
    if not (root/'delta.json').exists():seal53(dest,names,parts)
    m=read(root/'delta.json')
    require(m['previous']==HASH52 and m['labels']==names and m['stage']==parts,'snapshot moved')
    supports(root,m)
    alternate(HOME53 if dest=='result' else root,root,parts)
    print('END RELEASE',dest,m['parents'],m['open'],m['missing'],len(m['all4']),flush=True)
if __name__=='__main__':run(sys.argv[1])

