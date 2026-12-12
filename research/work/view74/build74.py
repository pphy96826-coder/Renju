"""Build a self-contained proof browser from a v67 frontier, overlays and replayed folds."""
import argparse,sys,gzip,hashlib,json,base64,datetime,re
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
BUNDLE=HERE.parent/'bundle60'
sys.path[:0]=[str(HERE.parent/'v73'),str(BUNDLE)]
PROFILE='7c560c3fa315acc30e0acdc222796355a3c9ccfe13df10d880b9bcae8f208bfb'
def key(p):
    return p[:2]+bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2]))
def point(v):
    return chr(65+v%15)+str(15-v//15)
from short70 import VERSION,ROOT,encoded,reopen
from independent70 import verify,unique,require
def sha(b):return hashlib.sha256(b).hexdigest()
def read(f):
    raw=f.read_bytes()
    return json.loads(gzip.decompress(raw) if f.suffix=='.gz' else raw,object_pairs_hook=unique)
OLD='a5d42a269b178f428ba4f95edef40e6efde9761c3d0fc19227f29689c798971a'
def fpath(s):return bytes.fromhex(s) if type(s)==str else bytes(s)
def data(folder,folds,full=False):
    ref=read(HERE/'index67.json')
    require(ref['seal']==OLD and ref['profile']==PROFILE,'reference')
    opened={key(fpath(x['path'])):x for x in ref['open']}
    additions=read(folder/'open.json')
    for x in additions:opened[key(fpath(x['path']))]=x
    claims={key(fpath(h)):(h,d,n) for h,d,n,_ in ref['claims']}
    for name in sorted((folder/'claims').glob('*.json*')):
        d=read(name)
        if 'graph' not in d:continue
        p=fpath(d['graph']['path']);h=p.hex()
        require(name.name.startswith(h+'.'),'claim name mismatch '+name.name)
        claims[key(p)]=(h,d['digest'],len(d['graph']['nodes']))
    rows=[];certs=[];roots=[];seen={};stats=Counter();active=[];examples={}
    checker=sha((ROOT/'witness73.cpp').read_bytes())
    def claim(p,record):
        h,orig,num=record
        name=h+'.json.gz'
        file=next((d/name for d in folds if (d/name).exists()),None)
        if not file:raise ValueError('missing fold '+name)
        src=read(file);g=src['nodes'];s=src['stats']
        require(src['format']=='fold74' and src['source']==orig and bytes(src['path']).hex()==h and
                src['profile']==PROFILE and src['version']==VERSION and src['checker']==checker and
                num==s['original'] and len(g)==s['retained'],'wrong fold '+h)
        active.append((h,orig,sha(file.read_bytes())))
        stats.update({k:v for k,v in s.items() if k not in ('max_ply','original_max')})
        certs.append([len(rows),h,orig,src['budget']])
        local={};boards={}
        def visit(i,q):
            k=key(q)
            if i in local:
                require(boards[i]==k,'wrong fold transposition')
                return local[i]
            j=len(rows);rows.append(None)
            local[i]=j;boards[i]=k;z=g[str(i)]
            if 'white' in z:
                ws=z['order'];b=z['black'];need=z['white']
                require(len(ws)==len(set(ws))==8 and set(need)==set(map(str,ws)) and b not in q,'bad choices')
                kids=[visit(need[str(w)],q+bytes([b,w])) for w in ws]
                d=2+max(rows[c][2] for c in kids)
                rows[j]=[0,b,d,ws,kids]
            elif 'short' in z:
                t=z['short'];b=t['b'];d=t['d'];x=bytes.fromhex(t['p'])
                require(t['mate10']==VERSION and key(x)==k and t['locked']==b and t['budget']==src['budget']
                    and t['mode']==2 and t['hint']==-1 and t['limit']==min(10,35-len(q)) and d<=9,'bad short')
                rows[j]=[3,b,d,t['digest'],x.hex()]
                if full:rows[j].append((h,i))
                uid=q[1]
                candidate=(d==9,d,-len(q))
                if candidate>examples.get(uid,((0,0,-99),))[0]:examples[uid]=(candidate,q,j,t)
            elif 'vcf' in z:
                a=z['vcf'];d=z['d']
                require(d in (2*len(a)-1,2*len(a)+1) and z['foldFrom']==max(0,d-9),'vcf')
                rows[j]=[1,a[0],d,a]
            else:
                require(z['terminal']=='B five' and z['d']==1,'bad terminal')
                rows[j]=[2,z['black'],1]
            require(d%2==1 and 1<=d<=35-len(q),'distance')
            return j
        r=visit(0,p)
        require(len(g)==len(local) and rows[r][2]+len(p)==s['max_ply'],'fold reach')
        return r
    missing={};active_open=[];by_parent={}
    def build(p):
        k=key(p)
        if k in seen:return seen[k]
        if k in claims:
            j=claim(p,claims[k])
            seen[k]=(j,frozenset())
        elif k in opened:
            e=opened[k];b=e['b'];ws=e['order']
            require(len(ws)==len(set(ws))==8 and not set(p)&set(ws+[b]) and b not in ws and
                    len(p)<34 and all(0<=v<225 for v in ws+[b]),'bad parent')
            active_open.append([p.hex(),b,ws])
            kids=[];unresolved=set()
            for rank,w in enumerate(ws,1):
                q=p+bytes([b,w]);child,tasks=build(q);kids.append(child)
                if child<0:missing.setdefault(key(q),(q,rank))
                unresolved.update(tasks)
            j=len(rows)
            if unresolved:
                rows.append([4,b,0,ws,kids,len(unresolved)])
                by_parent[j]=dict(p=list(p),id=j,need=sum(c<0 or rows[c][0]==4 for c in kids),
                                  direct=sum(c<0 for c in kids),pending=len(unresolved))
            else:
                d=2+max(rows[c][2] for c in kids)
                require(len(p)+d<=35,'assembled parent horizon')
                rows.append([5,b,d,ws,kids])
            seen[k]=j,frozenset(unresolved)
        else:return -1,frozenset([k])
        return seen[k]
    stage=[]
    for prev in ref['roots']:
        p=bytes(prev['p']);j,tasks=build(p)
        require(j>=0 and rows[j][0] in (0,4,5),'bad root')
        stage.append((prev,p,j,tasks))
    globalTasks=set()
    for prev,p,j,tasks in stage:
        pairs=[(list(q),rank) for k,(q,rank) in missing.items() if k in tasks]
        require(all(q[:2]==list(p) for q,_ in pairs),'task opening')
        parents=[r for r in by_parent.values() if r['p'][:2]==list(p)]
        parents.sort(key=lambda r:(-r['direct'],len(r['p']),r['pending']))
        require(len(tasks)==len(pairs) and not globalTasks.intersection(tasks),'task alias')
        globalTasks.update(tasks)
        roots.append(dict(p=list(p),id=j,old=prev['pending'],prior=prev['black'],pending=len(tasks),
                    paths=pairs,parents=parents))
    require(set(missing)==globalTasks,'task coverage')
    short={}
    for _,p,j,token in examples.values():
        raw=reopen(bytes.fromhex(token['p']),token)
        check=verify(raw,ROOT/'libmate10.so')
        require(raw['d']==check['d']==rows[j][2],'sample witness')
        short[str(j)]={'p':list(p),'proof':raw['proof'],'count':check}
    def walk(q):
        idx=next(x['id'] for x in roots if x['p'][1]==q[1])
        for n in range(2,len(q),2):
            require(idx>=0 and rows[idx][1]==q[n] and rows[idx][0] in (0,4,5),'bad path')
            z=rows[idx];idx=z[4][z[3].index(q[n+1])]
        return idx
    for r in roots:
        for a,rank in r['paths']:
            require(walk(a)==-1 and rows[walk(a[:-2])][3][rank-1]==a[-1],'wrong queue')
        for x in r['parents']:require(walk(x['p'])==x['id'],'wrong parent')
    for idx,item in short.items():require(walk(item['p'])==int(idx),'demo link')
    def good(j):return j>=0 and rows[j][0]!=4
    meta=dict(version=74,previous=67,profile=PROFILE,base=OLD,inputs=sha(encoded([active,sorted(active_open)])),
            engine=VERSION,checker=checker,statistics=dict(stats),pending=len(missing),parents=len(by_parent),
            solved2=sum(good(r['id']) for r in roots),solved4=sum(good(j) for r in roots for j in rows[r['id']][4]),
            assembled=sum(z[0]==5 for z in rows),certificates=len(certs),sumrows=len(rows))
    out=dict(meta=meta,roots=roots,short=short,rows=rows,certs=certs)
    return out,dict(meta=meta,active=active,open=active_open,
            results=[{k:r[k] for k in ['p','old','prior','pending','paths']} for r in roots])
def main(full=False):
    ap=argparse.ArgumentParser()
    ap.add_argument('--folder',type=Path,default=BUNDLE/'v74')
    ap.add_argument('--folds',nargs='+',type=Path,default=[HERE.parent/'fold74/results'])
    ap.add_argument('--out',type=Path,default=HERE/'full' if full else HERE)
    if full:
        ap.add_argument('--cache',type=Path,default=HERE/'strategy-cache')
        ap.add_argument('--jobs',type=int,default=3)
    ap.add_argument('--stamp')
    a=ap.parse_args()
    out,info=data(a.folder,a.folds,full)
    if full:
        from shapes74 import prepare,integrate
        prepare(info['active'],a.folds,a.cache,a.jobs)
        integrate(info['active'],a.folds,a.cache,out)
    a.out.mkdir(exist_ok=True,parents=True)
    print(info['meta'])
    print([(point(z['p'][1]),z['pending']) for z in info['results']])
    page=HERE/'board74.html.in'
    require(page.exists(),'viewer template missing')
    stamp=a.stamp or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    payload=base64.b64encode(gzip.compress(encoded(out),compresslevel=5,mtime=0)).decode()
    require(re.fullmatch(r'[0-9-]+ [0-9:]+ UTC',stamp),'invalid timestamp')
    raw=page.read_text().replace('__TIME__',stamp).replace('__DATA__',payload)
    (a.out/'Tree-v74.html').write_text(raw)
    info.update(html=sha(raw.encode()),stamp=stamp)
    (a.out/'viewer74.json').write_bytes(encoded(info))
    print(len(raw),info['html'])
if __name__=='__main__':main()
