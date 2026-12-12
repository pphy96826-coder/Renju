"""Read-only, standard-library cross-check of the rendered graph and all folded source links.
Run the folded certificate verifier separately to establish the underlying board claims.
"""
from pathlib import Path
from hashlib import sha256
import argparse,base64,gzip,json,re
from collections import Counter
HERE=Path(__file__).resolve().parent
WHITE2=(97,96,82,81,64,80,66,67)

def need(flag,why):
    if not flag:raise ValueError(why)
def unique(pairs):
    obj=dict(pairs)
    need(len(obj)==len(pairs),'duplicate JSON key')
    return obj
def load(raw):
    return json.loads(raw,object_pairs_hook=unique)
def digest(raw):return sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def position(p):return p[:2],tuple(sorted(p[::2])),tuple(sorted(p[1::2]))
def audit(folder,folds):
    metadata=load((folder/'viewer74.json').read_bytes())
    page=(folder/'Tree-v74.html').read_bytes()
    need(digest(page)==metadata['html'],'HTML digest')
    data=load(gzip.decompress(base64.b64decode(re.search(rb"atob\('([^']+)'",page).group(1),validate=True)))
    m=data['meta'];rows=data['rows'];refs=data['certs'];active=metadata['active'];opens=metadata['open']
    need(metadata['meta']==m and m['sumrows']==len(rows),'metadata')
    need(digest(canonical([active,sorted(opens)]))==m['inputs'],'inputs changed')
    need(len(active)==m['certificates']==len(refs),'receipt count')
    indexed={position(bytes.fromhex(h)):(bytes.fromhex(h),b,ws) for h,b,ws in opens}
    need(len(indexed)==len(opens),'duplicate parent')
    sources={};sums=Counter();used=set()
    def row(n):
        need(isinstance(n,int) and 0<=n<len(rows),'invalid child id')
        return rows[n]
    # Every folded node must match the page's representation, including DAG reuse and
    # all internal edges. Index numbers may differ, but every incoming mapping must agree.
    for (h,seal,fp),(first,rh,rs,budget) in zip(active,refs):
        p=bytes.fromhex(h);k=position(p)
        need(k not in sources and k not in indexed and (h,seal)==(rh,rs),'wrong receipt registration')
        sources[k]=first
        file=next((d/(h+'.json.gz') for d in folds if (d/(h+'.json.gz')).is_file()),None)
        need(file is not None,'missing fold '+h)
        raw=file.read_bytes()
        need(digest(raw)==fp,'wrong compressed source '+h)
        f=load(gzip.decompress(raw))
        need(f['source']==seal and bytes(f['path'])==p and f['budget']==budget,'wrong claim')
        need(f['version']==m['engine'] and f['checker']==m['checker'] and f['profile']==m['profile'],'wrong profile')
        sums.update({k:v for k,v in f['stats'].items() if k not in ('max_ply','original_max')})
        links={}
        def match(n,i,q):
            a=row(n);s=f['nodes'][str(i)]
            if i in links:
                need(links[i]==(n,position(q)),'wrong shared edge')
                return a[2]
            need(n not in used,'overlapping sources')
            links[i]=(n,position(q));used.add(n)
            if 'white' in s:
                need(len(a)==5 and a[0]==0 and a[1]==s['black'] and a[3]==s['order'] and len(a[4])==8,'wrong ranked branch')
                worst=max(match(c,s['white'][str(w)],q+bytes([a[1],w])) for c,w in zip(a[4],a[3]))
                need(a[2]==worst+2,'branch distance')
            elif 'short' in s:
                t=s['short']
                need(a[:5]==[3,t['b'],t['d'],t['digest'],t['p']] and position(bytes.fromhex(t['p']))==position(q),'short identity')
            elif 'vcf' in s:
                need(a==[1,s['vcf'][0],s['d'],s['vcf']] and s['foldFrom']==max(0,s['d']-9),'wrong forced line')
            else:
                need(a==[2,s['black'],1] and s['terminal']=='B five','wrong terminal')
            need(len(q)+a[2]<=35,'limit exceeded')
            return a[2]
        span=match(first,0,p)
        need(len(links)==len(f['nodes']) and len(p)+span==f['stats']['max_ply'],'unbound source node')
    need(dict(sums)==m['statistics'] and len(used)==sums['retained'],'source totals')
    taken=set();parents={};missing={};paths={};unclosed={};assembled=0
    def visit(p,i):
        nonlocal assembled
        k=position(p)
        if k in sources:
            need(i==sources[k],'wrong source graft')
            taken.add(k)
            return frozenset()
        if k not in indexed:
            need(i==-1,'unexpected closure')
            return frozenset([k])
        if k in parents:
            need(parents[k][0]==i,'wrong parent alias')
            return parents[k][1]
        q,b,ws=indexed[k];r=row(i)
        need(i not in used and r[1]==b and r[3]==ws and len(r[4])==8,'bad parent binding')
        used.add(i)
        left=set()
        for rank,(w,c) in enumerate(zip(ws,r[4]),1):
            child=p+bytes([b,w]);tasks=visit(child,c)
            left.update(tasks)
            if c<0:missing.setdefault(position(child),(list(child),rank))
        if left:
            need(len(r)==6 and r[0]==4 and r[2]==0 and r[5]==len(left),'wrong frontier')
            unclosed[i]=dict(id=i,p=list(p),direct=sum(c<0 for c in r[4]),need=sum(c<0 or row(c)[0]==4 for c in r[4]),pending=len(left))
        else:
            need(len(r)==5 and r[0]==5 and r[2]==2+max(row(c)[2] for c in r[4]),'uncertified assembled parent')
            assembled+=1
        parents[k]=(i,frozenset(left))
        return parents[k][1]
    answers=solved=0
    need(len(data['roots'])==len(WHITE2)==len(metadata['results']),'root count')
    for w,r,x in zip(WHITE2,data['roots'],metadata['results']):
        need(r['p']==[112,w] and all(r[key]==v for key,v in x.items()),'root record')
        todo=visit(bytes(r['p']),r['id']);solved+=int(not todo)
        answers+=sum(c>=0 and row(c)[0]!=4 for c in row(r['id'])[4])
        need(len(todo)==r['pending']==len(r['paths']) and
             {position(bytes(p)):(p,rank) for p,rank in r['paths']}=={k:missing[k] for k in todo},'wrong queue')
        need({a['id']:a for a in r['parents']}=={j:a for j,a in unclosed.items() if a['p'][1]==w},'parent menu')
    need(assembled==m['assembled'] and len(unclosed)==m['parents'],'parent totals')
    need(len(used)==len(rows) and set(sources)==taken and set(indexed)==set(parents),'orphan rows')
    need((len(missing),answers,solved)==(m['pending'],m['solved4'],m['solved2']),'frontier totals')
    for id,example in data['short'].items():
        a=row(int(id))
        need(a[0]==3 and digest(canonical(example['proof']))==a[3] and
             position(bytes(example['p']))==position(bytes.fromhex(a[4])),'wrong interactive sample')
    return dict(html=metadata['html'],claims=len(sources),rows=len(used),pending=len(missing),
                solved4=answers,solved2=solved,assembled=assembled,parents=len(unclosed))
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--dir',type=Path,default=HERE/'full')
    cli.add_argument('--folds',type=Path,nargs='+',default=[HERE.parent/'fold74/results'])
    a=cli.parse_args();print(json.dumps(audit(a.dir,a.folds),sort_keys=True))
