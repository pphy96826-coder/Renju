"""Rebuild the offline E11 study. Replay all packed certificate digests at width 8."""
import argparse, gzip, hashlib, json, sys
from pathlib import Path
from collections import defaultdict
from itertools import product
HERE=Path(__file__).resolve().parent
STEM=bytes.fromhex('704080')
BASE='ddfa6e8193ec4eff7acd5d8ea0fe5e464ea7d02af9d706805da437c6e6637e28'
SOURCE='d90bc5d655515c5e68bd0f26b778894fe55cb2ce291e0938cf96c3a241438873'
def read(src):
    raw=src.read_bytes()
    return json.loads(gzip.decompress(raw) if src.suffix=='.gz' else raw)
def sha(src):return hashlib.sha256(src.read_bytes()).hexdigest()
def require(ok,what):
    if not ok:raise ValueError(what)
def pos(p):return p[:2],tuple(sorted(p[::2])),tuple(sorted(p[1::2]))
def compact(g):
    """Local DAG indexes, with a path to a longest reply at every internal node."""
    rows=[None]*len(g['nodes'])
    def walk(i):
        if rows[i] is not None:return rows[i][-1]
        z=g['nodes'][i]
        if 'white' in z:
            children=[z['white'][str(w)] for w in z['order']]
            depths=[walk(j) for j in children]
            rows[i]=[0,z['black'],z['order'],children,depths.index(max(depths)),max(depths)+2]
        elif 'vcf' in z:
            rows[i]=[1,z['vcf'][0],z['vcf'],2*len(z['vcf'])-1]
        else:
            rows[i]=[2,z['black'],1]
        return rows[i][-1]
    require(len(g['path'])+walk(0)<=35 and all(rows),'unreachable or over horizon')
    return rows
def portfolio(groups):
    """Minimize distinct unproved White 6 positions across eight fixed Black 5 decisions."""
    identifiers={};rows=[]
    for g in groups:
        scores=[]
        for o in g['opts']:
            a=STEM+bytes([g['w'],o['b']]);mask=0
            for w in o['branches']:
                if w['proof'] is not None:continue
                k=pos(a+bytes([w['w']]))
                mask|=1<<identifiers.setdefault(k,len(identifiers))
            scores.append(mask)
        rows.append(scores)
    best=None;n=0
    for ids in product(*(range(len(row)) for row in rows)):
        mask=0;routes=0
        for row,i in zip(rows,ids):
            mask|=row[i];routes+=row[i].bit_count()
        value=(mask.bit_count(),routes,sum(i!=0 for i in ids),ids)
        n+=1
        if best is None or value<best:best=value
    distinct,count,_,ids=best
    covered=defaultdict(list)
    for i,k in enumerate(ids):
        g=groups[i];o=g['opts'][k]
        for j,w in enumerate(o['branches']):
            if w['proof'] is None:covered[pos(STEM+bytes([g['w'],o['b'],w['w']]))].append([i,k,j])
    require(len(covered)==distinct and sum(map(len,covered.values()))==count,'wrong portfolio')
    return dict(ids=list(ids),routes=count,count=distinct,n=n,targets=sorted(covered.values(),key=lambda a:(-len(a),a[0])))

def pack(root,stage='final',support=None,data=None):
    sys.path.insert(0,str(root))
    from verify8 import validate8,ranks,D
    from width49 import A
    require(root==D,'wrong verifier')
    d=data or root/'v67';v=root/'v66'
    prefix='preview-' if stage=='preview' else ''
    support=support or prefix+'support.json.gz'
    sources={}
    def load(p):
        sources[str(p.relative_to(root)) if p.is_relative_to(root) else 'v67/'+p.name]=sha(p);return read(p)
    raw=load(v/'nested.json');snap=load(d/(stage+'.json'))
    require(sha(v/'nested.json')==SOURCE and raw['criterion']=='maximin' and raw['ms']==2100,'different opening study')
    require(raw['base']==snap['base']==BASE and raw['profile']==snap['profile'],'mixed input')
    profile=bytes.fromhex(raw['profile'])
    for name,digest in snap['inputs'].items():
        require(sha(v/name)==digest,'source drift '+name)
        sources['v66/'+name]=digest
    maxdoc=load(v/'maximin.json')
    mr,=[r for r in maxdoc['rows'] if r['p']==STEM[:2].hex()]
    mo,=[o for o in mr['options'] if o['b']==STEM[-1]]
    group=raw['rows'][:8]
    require(maxdoc['profile']==raw['profile'] and maxdoc['base']==BASE and mr['best']==STEM[-1] and
            [bytes.fromhex(r['p']) for r in group]==[STEM+bytes([w]) for w in mo['ws']],'different White 4 order')
    prior={r['p']:r for r in load(v/'second/tested.json')['rows']}
    entries={(r['p'],r['b']):r for r in snap['rows']}
    require(len(snap['rows'])==len(entries)==31 and len(prior)==8,'wrong branches')
    states={};routes=defaultdict(list);groups=[];claimed=[]
    for i,r in enumerate(group):
        p=bytes.fromhex(r['p']);row=prior[r['p']]
        require(r['best']==row['b'],'different v66 entry')
        opts=[]
        for o in r['options']:
            if o['floor']!=1:continue
            b=o['b'];ws=o['ws'];e=entries.pop((r['p'],b))
            require(o['mean']==1 and not o['shadow'] and e['ws']==ws and len(set(ws))==len(o['after'])==len(ws)==8,'order mismatch')
            require(len(set(e['left']))==len(e['left']) and set(e['left'])<=set(ws) and bool(e['claim'])==(not e['left']),'inconsistent claim')
            first=r['best']==b
            if first:require(row['ws']==ws and set(e['left'])<=set(row['left']),'v66 regression')
            branches=[]
            for j,(w,z) in enumerate(zip(ws,o['after'])):
                q=p+bytes([b,w]);k=pos(q);value=z['value'];is_proved=w not in e['left']
                require(max(q)<225 and len(set(q))==6 and k==pos(bytes.fromhex(z['q'])) and value['rate']==1 and value['ms']==2100,'unmatched white response')
                require(states.setdefault(k,is_proved)==is_proved,'transposed boards disagree')
                routes[k].append([i,len(opts),j])
                branches.append(dict(w=w,e=value['eval'],hint=value['move'],proof=None))
            opt=dict(b=b,first=first,prior=row['left'] if first else None,branches=branches,claim=e['claim'],need=len(e['left']))
            if e['claim']:claimed.append((p,opt))
            opts.append(opt)
        require(any(o['first'] for o in opts),'missing incumbent')
        groups.append(dict(w=p[3],opts=opts))
    require(not entries and len(states)==238 and sum(map(len,routes.values()))==248,'wrong study scope')
    graphs=[];links={};orders={}
    for x in load(d/support):
        g=x['graph'];q=bytes(g['path']);k=pos(q)
        if k not in states:continue
        require(states[k] and len(g['nodes'])==x['nodes'],'support for unproved or wrong count')
        rank=ranks(g)
        require(validate8(g,rank,profile,35).hex()==x['digest'],'bad width-eight digest')
        for board,ws in rank.items():
            require(orders.setdefault(board,ws)==ws,'different frozen replies')
        if k in links:
            require(graphs[links[k]]['digest']==x['digest'],'ambiguous support')
            continue
        links[k]=len(graphs)
        graphs.append(dict(nodes=compact(g),digest=x['digest'],path=list(q)))
    require(links.keys()=={k for k,v in states.items() if v},'incomplete white 6 support')
    for k,occurrences in routes.items():
        for i,t,j in occurrences:
            branch=groups[i]['opts'][t]['branches'][j]
            branch['proof']=links.get(k)
            branch['shared']=[a for a in occurrences if a!=[i,t,j]]
    archive=d/(stage+'.json.gz')
    parental={}
    if archive.exists():
        published=load(archive)
        for cert in published:
            g=cert['graph'];key=(bytes(g['path']),g['nodes'][0]['black'])
            require(key not in parental and len(g['nodes'])==cert['nodes'] and
                    validate8(g,ranks(g),profile,35).hex()==cert['digest'],'bad parent certificate')
            parental[key]=cert
        require(len(parental)==len(claimed),'parent report mismatch')
    for p,o in claimed:
        if archive.exists():
            cert=parental[(p,o['b'])]
            require(cert['digest']==o['claim'],'black 5 digest mismatch')
            o['nodes']=cert['nodes']
        body=dict(black=o['b'],order=[w['w'] for w in o['branches']],children={str(w['w']):graphs[w['proof']]['digest'] for w in o['branches']})
        require(A.digest(profile+A.pos(p)+A.js(body)).hex()==o['claim'],'parent digest differs from child proofs')
    summary=dict(boards=len(states),solved=sum(states.values()),paths=sum(map(len,routes.values())),
        proved=sum(len(v) for k,v in routes.items() if states[k]),shared=sum(len(v)>1 for v in routes.values()),
        nodes=sum(len(g['nodes']) for g in graphs),claims=len(claimed),closed=len(set(p for p,_ in claimed)))
    verified=d/(prefix+'verification.json')
    if verified.exists() and stage in ('preview','final'):
        audit=load(verified)
        require(audit['base']==BASE and audit['profile']==snap['profile'] and audit['inputs']==snap['inputs']
                and audit['closed']==summary['closed'],'disagreeing audit')
        require(audit['coverage'][prefix+'support']==dict(sha256=sha(d/support),graphs=summary['solved'],nodes=summary['nodes']),'support manifest mismatch')
    return dict(stem=list(STEM),schedule=portfolio(groups),stage=stage,summary=summary,groups=groups,graphs=graphs,profile=profile.hex(),hashes=sources)
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('bundle',type=Path,nargs='?',default=HERE if (HERE/'verify8.py').exists() else HERE.parent/'bundle60')
    cli.add_argument('--data',type=Path,help='alternate v67 snapshot directory')
    cli.add_argument('--stage',default='final')
    cli.add_argument('--support')
    cli.add_argument('--out',type=Path,default=HERE/'Eight-v67.html')
    args=cli.parse_args()
    db=pack(args.bundle.resolve(),args.stage,args.support,args.data.resolve() if args.data else None)
    payload=json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    args.out.write_text((HERE/'eight.html.in').read_text().replace('__PAYLOAD__',payload))
    print(db['summary'],'bytes',args.out.stat().st_size)
