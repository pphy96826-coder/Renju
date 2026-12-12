"""Portable local-proof shard index. A gap can never be exported as a complete parent."""
import sys,gzip,json,hashlib,collections
from pathlib import Path
D=Path(__file__).resolve().parents[1]
for path in (D/'base/graph-v43/src',D.parent/'graph-v43/src'):
    if (path/'closure43.py').exists():sys.path.insert(0,str(path));break
import closure43 as cl
require=cl.demand
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(name):return json.loads((D/name).read_bytes())
META=read('puyue.json')
P=bytes(META['root'][:-1]);L=P+bytes([127,142])
def points(m):
    require(0<=m<1<<225,'bad mask')
    while m:yield (m&-m).bit_length()-1;m&=m-1
def compile_doc(q,t):
    nodes=[]
    def rec(p,item):
        i=len(nodes);nodes.append(None)
        if 'subs' not in item:nodes[i]=item;return i
        b=item['black'];a=p+bytes([b]);kids={}
        for w,u in item['subs'].items():
            kids[str(w)]=rec(a+bytes([int(w)]),u)
        for line,m in item['groups']:
            for w in points(int(m,16)):
                require(str(w) not in kids,'overlap')
                kids[str(w)]=len(nodes);nodes.append(dict(vcf=list(line)))
        require(set(map(int,kids))==set(range(225))-set(a),'missing White')
        nodes[i]=dict(black=b,white=kids);return i
    rec(q,t)
    return dict(path=list(q),nodes=nodes,cap=35,scope='all empty White points, no pass, 35 total plies, local continuation')

def index(prefix,directory,judge=False):
    pool=set(range(225))-set(prefix)
    require(len(pool)==225-len(prefix) and max(prefix)<225,'prefix')
    listing={};modes=collections.Counter()
    def push(w,z,where):
        q=prefix+bytes([w])
        require(w in pool and z['w']==w and z['verified'] and z['path']==cl.group(q),'shard key')
        raw=(D/where).read_bytes()
        require(sha(raw)==z['sha256'],'compact hash')
        doc=compile_doc(q,json.loads(gzip.decompress(raw)))
        n=cl.verify(doc,judge)
        require(n==z['nodes'] and sha(cl.js(doc))==z['digest'],'document')
        listing[str(w)]=dict(move=cl.group([w]),nodes=n,digest=z['digest'],via=z['via'],source=where)
        modes[z['via']]+=1
        pool.remove(w)
    if prefix==P:
        check=read('recheck.json')
        require(check['digest']==META['digest'] and check['root_verified'] and len(check['children'])==214,'H6')
        push(142,dict(w=142,path=META['path'],nodes=META['nodes'],digest=META['digest'],sha256=META['compact'],verified=True,via='full H6'),'puyue-compact.json.gz')
    for f in sorted((D/directory).glob('[0-9]*.json')):
        z=read(f);push(int(f.stem),z,directory+'/'+f.name+'.gz')
    return dict(path=list(prefix),after=cl.group(prefix),total=225-len(prefix),closed=len(listing),
                complete=not pool,missing=[cl.group([m]) for m in sorted(pool)],covered=listing,
                modes=dict(modes),node_sum=sum(v['nodes'] for v in listing.values()),
                digest=sha(cl.js(listing)))
def build(judge=False):
    require(cl.group(P)=='H8 G9 G7 I9 F7 F9 H9 E6 I6' and cl.group(L).endswith('H7 H6'),'root')
    return dict(cap=35,pass_allowed=False,judge=META['judge'],first=index(P,'parent/proved',judge),nested=index(L,'parent/cross',judge))
def show(x):
    for key in ('first','nested'):
        t=x[key]
        print(t['after'],t['closed'],t['total'],t['node_sum'],t['missing'][:24],flush=True)
if __name__=='__main__':
    out=build('--judge' in sys.argv)
    if '--save' in sys.argv:
        f=D/'parent/catalog.tmp';f.write_bytes(cl.js(out));f.replace(D/'parent/catalog.json')
    elif (D/'parent/catalog.json').exists():
        require(out==read('parent/catalog.json'),'catalog mismatch')
    show(out)
