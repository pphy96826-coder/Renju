"""Rebuild active width-eight coverage and verify folded leaves independently of the HTML renderer."""
from fold74 import *
from audit74 import stats
BASE=HERE.parent/'view74';NEW=HERE.parent/'bundle60/v74'
OLD='a5d42a269b178f428ba4f95edef40e6efde9761c3d0fc19227f29689c798971a'
ORDER=bytes([97,96,82,81,64,80,66,67])
def rootkey(p):
    require(2<=len(p)<=34 and len(p)%2==0 and p[0]==112 and p[1] in ORDER,'unexpected root')
    return p[:2]+key(p)
def check_receipt(job):
    h,source,file_sha,sfile,folded,skip=job
    require(sha(folded.read_bytes()).hex()==file_sha,'changed folded receipt '+h)
    d=read(folded)
    require(d['format']=='fold74' and d['version']==VERSION and d['checker']==RULE and d['source']==source and
            d['profile']==PROFILE.hex() and bytes(d['path']).hex()==h,'wrong version or root')
    ranks={}
    if not skip:
        src=Source(read(sfile))
        verify(src,d)
        ranks=src.ranks
    return h,d['stats'],folded.stat().st_size,ranks,d['nodes']['0'].get('black')
def lookup(folder,h):
    return next((p for p in (folder/(h+'.json.gz'),folder/(h+'.json')) if p.is_file()),None)
def audit(info,folder=NEW,folds=(HERE/'results',),jobs=4,cached=False):
    ref=read(BASE/'index67.json')
    require(ref['seal']==OLD and ref['profile']==PROFILE.hex(),'wrong baseline')
    meta=info['meta'];active=info['active'];opening=info['open']
    require(meta['base']==OLD and meta['profile']==PROFILE.hex() and meta['engine']==VERSION and
            meta['checker']==RULE and meta['inputs']==sha(encoded([active,sorted(opening)])).hex(),'input digest')
    cache=set()
    if cached:
        baseline=read(HERE/'baseline.json')
        require(baseline['version']==VERSION and baseline['checker']==RULE,'changed cache')
        cache=set(map(tuple,baseline['files']))
    originals={h:d for h,d,n,t in ref['claims']}
    extra={}
    overrides=folder/'claims'
    for f in sorted(overrides.glob('*.json*')):
        rec=read(f)
        if 'graph' not in rec:continue
        p=bytes(rec['graph']['path'])
        require(f.name.split('.')[0]==p.hex(),'claim filename')
        extra[rootkey(p)]=(p.hex(),rec['digest'],f)
    todo=[];certs={}
    for h,source,digest in active:
        p=bytes.fromhex(h);k=rootkey(p)
        require(k not in certs,'duplicate active claim')
        if k in extra:
            seq,seal,sfile=extra[k]
            require((h,source)==(seq,seal),'wrong override')
        else:
            require(originals[h]==source,'wrong old root')
            sfile=lookup(BASE/'claims',h)
        folded=next((f for d in folds if (f:=lookup(d,h)) is not None),None)
        require(folded is not None and sfile is not None,'missing receipt '+h)
        certs[k]=h
        todo.append((h,source,digest,sfile,folded,(h,source,digest) in cache))
    rows=[];ranks={};roots={};counts=Counter()
    def bind(k,v):
        require(ranks.setdefault(k,v)==v,'rank conflict')
    with mp.get_context('fork').Pool(jobs) as pool:
        for h,st,n,local,b in pool.imap_unordered(check_receipt,todo):
            rows.append(dict(st,bytes=n))
            counts.update({k:v for k,v in st.items() if k not in ('max_ply','original_max')})
            prefix=bytes.fromhex(h[:4])
            for k,v in local.items():bind(prefix+k,v)
            roots[h]=b
    require(meta['certificates']==len(rows) and dict(counts)==meta['statistics'],'wrong statistics')
    # Open parents are verified from their own supplied move orders. Cross-check each action
    # against the original open list or the newest overriding record for that board.
    roster={}
    for z in ref['open']+read(folder/'open.json'):
        x=z['path'];p=bytes.fromhex(x) if type(x)==str else bytes(x)
        roster[rootkey(p)]=(z['b'],z['order'])
    parents={}
    for h,b,ws in opening:
        p=bytes.fromhex(h);k=rootkey(p)
        require(k not in parents and k not in certs and (b,ws)==roster[k],'bad open parent')
        require(type(ws)==list and len(set(ws))==len(ws)==8 and len(p)<=32,'incomplete ranking')
        a=Board();lib.board_init(C.byref(a));area=0
        for m in (*p,b):
            area=put(a,m,area);require(not a.reason,'terminal parent')
        q=p+bytes([b])
        bind(p[:2]+key(q),ws)
        for w in ws:
            copy=Board.from_buffer_copy(a)
            put(copy,w,area);require(not copy.reason,'White win')
        parents[k]=(b,ws)
    # A missing edge remains unresolved. Propagate closure only across eight actual children.
    visited={};missing={};used=set()
    def visit(p):
        k=rootkey(p)
        if k in certs:used.add(k);return frozenset()
        if k in visited:return visited[k]
        if k not in parents:return frozenset([k])
        b,ws=parents[k];left=set()
        for r,w in enumerate(ws,1):
            q=p+bytes([b,w]);sk=rootkey(q)
            if sk not in parents and sk not in certs:missing.setdefault(sk,(q,r))
            left.update(visit(q))
        visited[k]=frozenset(left)
        return visited[k]
    results=[];solved4=0
    require(len(info['results'])==len(ORDER),'wrong opening count')
    for w,row in zip(ORDER,info['results']):
        p=bytes([112,w]);k=rootkey(p)
        require(bytes(row['p'])==p and (k in parents or k in certs),'opening mismatch')
        left=visit(p)
        paths={rootkey(bytes(path)):(bytes(path),r) for path,r in row['paths']}
        require(len(paths)==len(row['paths'])==len(left)==row['pending'] and set(paths)==left and
                all(missing[k]==v for k,v in paths.items()),'frontier mismatch')
        if k in certs:solved4+=8
        else:
            b,ws=parents[k]
            solved4+=sum(not visit(p+bytes([b,w])) for w in ws)
        results.append(dict(path=p.hex(),pending=len(left),closed=not left))
    require(set(visited)==set(parents) and used==set(certs),'unreachable active inputs')
    assembled=sum(not v for v in visited.values())
    metrics=dict(pending=len(missing),parents=len(visited)-assembled,assembled=assembled,
                 solved2=sum(r['closed'] for r in results),solved4=solved4,
                 sumrows=counts['retained']+len(visited))
    require(all(meta[k]==v for k,v in metrics.items()),'incorrect closure counts')
    return dict(profile=PROFILE.hex(),inputs=meta['inputs'],scope='frozen eight, 35 total plies',
                cached=sum(job[-1] for job in todo),replayed=sum(not job[-1] for job in todo),
                checked_ranks=len(ranks),results=results,stats=stats(rows),**metrics)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest',type=Path,nargs='?',default=BASE/'viewer74.json')
    ap.add_argument('--folder',type=Path,default=NEW)
    ap.add_argument('--folds',type=Path,nargs='+',default=[HERE/'results'])
    ap.add_argument('-j','--jobs',type=int,default=4)
    ap.add_argument('--cached',action='store_true',help='trust known baseline fold digests, replay only changes')
    ap.add_argument('-o','--output',type=Path)
    opt=ap.parse_args()
    info=read(opt.manifest)
    report=audit(info,opt.folder,opt.folds,opt.jobs,opt.cached)
    if opt.output:atomic(opt.output,encoded(report))
    print(json.dumps(report,indent=1))
