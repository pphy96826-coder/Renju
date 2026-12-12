"""Renju v68 portable structural replay (Python 3.9+). Run in the bundle, or pass the bundle root.
This checks board identity, rank consistency, explicit DAG structure and hashes.
It does not adjudicate forbidden moves, VCF threats or generated-zone legality.
"""
import argparse
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path

PROFILE='7c560c3fa315acc30e0acdc222796355a3c9ccfe13df10d880b9bcae8f208bfb'
BASE='a5d42a269b178f428ba4f95edef40e6efde9761c3d0fc19227f29689c798971a'
INPUTS={'v66/nested.json':'d90bc5d655515c5e68bd0f26b778894fe55cb2ce291e0938cf96c3a241438873',
        'v67/final.json':'ecd03d08378fab8e6474cfa486e7e696edb025b45782e321b7c28519ecf748ab',
        'v67/support.json.gz':'1b7f0dc483201a79157c1469d809e1e954096b02d94876d39040f0814fb6ea0d',
        'v67/pivot.json':'6a4516b4ee12f08fae7e03ccbb116a1b847ad7bb9ac5230bf383cf913f4399c5'}
STEM=bytes.fromhex('704080')
P=bytes.fromhex('704080246232')
G13='619d64ec1b5a9b9315b9c28da61045a76033cc7ae2ff58c5ae773bf3d71fc9fb'

def need(ok,*reason):
    if not ok:raise ValueError(' '.join(map(str,reason)))
def pairs(v):
    obj=dict(v);need(len(v)==len(obj),'duplicate JSON key');return obj
def read(f):
    data=Path(f).read_bytes()
    return json.loads(gzip.decompress(data) if str(f).endswith('.gz') else data,object_pairs_hook=pairs)
def co(n):return chr(65+n%15)+str(15-n//15)
def raw(p):return bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2]))
def point(m,p):return type(m) is int and 0<=m<225 and m not in p
def path(v):
    need(type(v) is list and all(point(m,()) for m in v),'invalid path')
    p=bytes(v)
    need(p[:2]==STEM[:2] and len(p)==len(set(p)) and 2<=len(p)<=34 and len(p)%2==0,'invalid board',p.hex())
    return p
def hx(h):
    p=bytes.fromhex(h);need(p.hex()==h,'noncanonical path',h)
    return path(list(p))
def digest(p,data):
    b=json.dumps(data,sort_keys=True,separators=(',',':')).encode()
    return sha256(bytes.fromhex(PROFILE)+sha256(raw(p)).digest()+b).hexdigest()
def parent_hash(p,b,ws,children):
    need(set(ws)==set(children),'child set',p.hex())
    return digest(p,dict(black=b,order=ws,children={str(m):children[m] for m in ws}))

class Register:
    def __init__(self):
        self.ranks={};self.book=set();self.used=set();self.exported=set()
    def register(self,a,ws,book=False):
        need(len(a)%2==1 and len(a)<=33 and len(a)==len(set(a)) and max(a)<225,'rank scope',a.hex())
        need(type(ws) is list and len(ws)==8 and all(point(m,a) for m in ws) and len(set(ws))==8,'white order',a.hex())
        k=raw(a);need(self.ranks.setdefault(k,ws)==ws,'frozen order mismatch',a.hex())
        if book:self.book.add(k)
        else:self.used.add(k)
    def overlay(self,f):
        if not f.exists():return
        rows=read(f)
        if isinstance(rows,dict):rows=rows.get('rows',rows)
        for h,ws,*_ in (rows.items() if isinstance(rows,dict) else rows):
            if not h.startswith('7040'):continue
            a=bytes.fromhex(h)
            if len(a)<=33:
                self.register(a,ws,True)
                if f.name=='ranks.json':
                    need(raw(a) not in self.exported,'duplicate exported ranking',h)
                    self.exported.add(raw(a))

class Graph:
    def __init__(self,c,r,expected=None):
        g=c['graph'];p=path(g['path'])
        if expected is not None:need(p==expected,'root path',p.hex(),expected.hex())
        self.p=p;self.ns=g['nodes'];self.c=c;self.ids={};self.board={};self.routes={}
        need(type(c['nodes']) is int and c['nodes']==len(self.ns)>0,'node count',p.hex())
        def walk(q,j):
            need(type(j) is int and 0<=j<len(self.ns) and len(q)<=34,'edge',q.hex(),j)
            k=raw(q)
            if j in self.routes:
                need(j in self.ids and self.board.get(k)==j,'cycle or board mismatch',q.hex(),j)
                return self.ids[j]
            need(k not in self.board,'duplicate board',q.hex(),j)
            self.board[k]=j;self.routes[j]=q;z=data=self.ns[j]
            if 'white' in z:
                need(set(z)=={'black','order','white'} and point(z['black'],q),'black move',q.hex())
                a=q+bytes([z['black']]);ws=z['order'];r.register(a,ws)
                need(type(z['white']) is dict and set(z['white'])==set(map(str,ws)),'missing white edge',q.hex())
                h=parent_hash(q,z['black'],ws,{w:walk(a+bytes([w]),z['white'][str(w)]) for w in ws})
            else:
                if 'vcf' in z:
                    v=z['vcf']
                    need(set(z)=={'vcf'} and type(v) is list and v and all(point(m,q) for m in v) and len(v)==len(set(v)) and len(q)+2*len(v)-1<=35,'VCF shape',q.hex())
                else:need(set(z)=={'black','terminal'} and z['terminal']=='B five' and point(z['black'],q),'terminal',q.hex())
                h=digest(q,data)
            self.ids[j]=h;return h
        self.h=walk(p,0)
        need(self.h==c['digest'] and len(self.ids)==len(self.ns),'digest or unreachable node',p.hex())
    def edge(self,p,b,ws):
        z=self.ns[self.board[raw(p)]]
        need(z.get('black')==b and z.get('order')==ws,'wrong action or order',p.hex())
    def includes(self,child,dst):
        # A previously visited branch may choose a different continuation on an identical board.
        need(raw(dst)==raw(child.p) and raw(dst) in self.board,'missing witness root',dst.hex())
        j=self.board[raw(dst)]
        if self.ids[j]==child.h:return True
        seen=set();collisions=[]
        def walk(i,q):
            if i in seen:return
            seen.add(i)
            t=self.board[raw(q)]
            if self.ids[t]==child.ids[i]:return
            if not self.routes[t].startswith(dst):
                collisions.append((q,self.routes[t]));return
            z=child.ns[i];s=self.ns[t]
            need('white' in z and z['black']==s.get('black') and z['order']==s.get('order'),'unexplained replacement',q.hex())
            for w in z['order']:walk(z['white'][str(w)],q+bytes([z['black'],w]))
        walk(0,dst);need(collisions,'no transposition accounts for changed hash',dst.hex())
        return False

class Merge:
    """Rebuild the first-encounter DAG from component graphs, visiting White in frozen order."""
    def __init__(self):self.memo={}
    def add(self,g,dst):
        need(raw(g.p)==raw(dst),'graft board mismatch',dst.hex())
        def visit(q,j):
            k=raw(q)
            if k in self.memo:return self.memo[k]
            z=g.ns[j]
            if 'white' in z:
                h=parent_hash(q,z['black'],z['order'],{w:visit(q+bytes([z['black'],w]),z['white'][str(w)]) for w in z['order']})
            else:h=digest(q,z)
            self.memo[k]=h;return h
        return visit(dst,0)
    def glue(self,p,b,ws,children):
        k=raw(p);need(k not in self.memo,'duplicate parent');self.memo[k]=parent_hash(p,b,ws,children)
        return self.memo[k]
    def matches(self,g):
        need(len(self.memo)==len(g.ns) and all(self.memo.get(k)==g.ids[j] for k,j in g.board.items()),'reassembled DAG mismatch',g.p.hex())

class Audit:
    def __init__(self,root):
        self.root=Path(root);self.d=self.root/'v68';self.reg=Register()
        for f,h in INPUTS.items():
            path=self.root/f
            if f.endswith('pivot.json') and not path.exists():continue
            need(sha256(path.read_bytes()).hexdigest()==h,'baseline changed',f)
        self.reg.overlay(self.root/'v67/patch/extra.json')
        self.reg.overlay(self.d/'ranks.json')
        self.reg.overlay(self.d/'trial-orders.json')
        nested=read(self.root/'v66/nested.json');final=read(self.root/'v67/final.json')
        need(nested['profile']==final['profile']==PROFILE,'profile')
        branch,=[r for r in nested['parents'] if not r['shadow']]
        need(branch['a']==STEM.hex(),'Black 3')
        self.order=branch['ws'];self.reg.register(STEM,self.order,True)
        self.options={};self.old={};self.parents={};scope={}
        for row in nested['rows']:
            if not row['p'].startswith(STEM.hex()):continue
            p=hx(row['p']);need(len(p)==4 and p[-1] in self.order,'white 4')
            for o in row['options']:
                if o['floor']!=1:continue
                a=p+bytes([o['b']]);ws=o['ws']
                need(not o['shadow'] and len(o['after'])==8 and all(y['value']['rate']==1 and raw(hx(y['q']))==raw(a+bytes([w])) for w,y in zip(ws,o['after'])),'selection',a.hex())
                self.reg.register(a,ws,True);self.options[a]=ws
        need(len(self.options)==len(final['rows'])==31,'candidate count')
        for row in final['rows']:
            a=hx(row['p'])+bytes([row['b']])
            need(row['ws']==self.options[a] and row['left']==[w for w in row['ws'] if w in row['left']],'baseline order',a.hex())
            for w in row['ws']:
                q=a+bytes([w]);k=raw(q);ok=w not in row['left']
                need(scope.setdefault(k,ok)==ok,'inconsistent baseline',q.hex())
        for c in read(self.root/'v67/support.json.gz'):
            g=Graph(c,self.reg);q=g.p
            need(len(q)==6 and q[:-1] in self.options and q[-1] in self.options[q[:-1]] and raw(q) not in self.old,'old claim',q.hex())
            self.old[raw(q)]=g
        need(len(scope)==238 and len(self.old)==157 and set(self.old)=={k for k,v in scope.items() if v},'support coverage')
        self.reg.book.update(self.reg.used);self.reg.used.clear()
    def parent(self,c,expected):
        g=Graph(c,self.reg,expected);p=g.p
        need(p[:3]==STEM and len(p)==4 and p[-1] in self.order,'White 4 root',p.hex())
        b=g.ns[0]['black'];a=p+bytes([b]);ws=self.options[a]
        g.edge(p,b,ws);old=exact=0
        for w in ws:
            q=a+bytes([w]);k=raw(q)
            if k in self.old:old+=1;exact+=int(g.ids[g.board[k]]==self.old[k].h)
        need(self.parents.setdefault(p,g).h==g.h,'conflicting claim',p.hex())
        return g,dict(white4=co(p[-1]),black5=co(b),nodes=len(g.ns),digest=g.h,previous=old,previous_digest_matches=exact)
    def g13(self):
        before=read(self.d/'before.json');after=read(self.d/'after.json')
        need([e['b'] for e in before]==[22,78]==[e['b'] for e in after] and before[0]==after[0] and after[1]['left']=={},'before/after')
        pivot=self.root/'v67/pivot.json'
        if pivot.exists():
            row,=[x for x in read(pivot)['rows'] if x['p']==P.hex()]
            need([(o['b'],o['ws']) for o in row['options'] if o['floor']==1]==[(x['b'],x['ws']) for x in before],'pivot order')
        for b0,b1 in zip(before,after):
            a=P+bytes([b0['b']]);ws=b0['ws']
            need(ws==b1['ws'],'changed white 8')
            self.reg.register(a,ws,True)
            for w,terms in b0['left'].items():
                prefix=a+bytes([int(w)])
                need(int(w) in ws and terms and all(hx(h).startswith(prefix) for h in terms),'wrong terminal prefix',w)
        pick=before[1];need({w:len(ts) for w,ts in pick['left'].items()}=={'22':5,'21':10,'95':6},'frontier changed')
        jobs=[h for _,terms in sorted(pick['left'].items(),key=lambda t:len(t[1])) for h in terms]
        folder=self.d/'target';plan=read(folder/'plan.json');summary=read(folder/'summary.json')
        need(plan['tasks']==jobs and plan['profile']==PROFILE and len({raw(hx(h)) for h in jobs})==len(jobs)==21,'target order')
        need({f.name for f in folder.glob('*.json.gz')}=={h+'.json.gz' for h in jobs},'target file list')
        target=[];stats=Counter()
        for h in jobs:
            x=read(folder/(h+'.json.gz'))
            need(x['path']==h and x['profile']==PROFILE and x['closed'] is True and not x['gaps'] and len(x['proofs'])==1,'target',h)
            t=Graph(x['proofs'][0],self.reg,hx(h));target.append(t)
            stats.update(tasks=1,solved=1,certificates=1,nodes=len(t.ns),queries=x['counts'].get('black',0))
        need(summary['complete'] is True and summary['stats']==dict(stats),'target summary')
        sides={}
        for row in after:
            for w in row['ws']:
                if str(w) in row['left']:continue
                q=P+bytes([row['b'],w]);sides[q]=Graph(read(self.d/(q.hex()+'.json')),self.reg,q)
        g,entry=self.parent(read(self.d/'after-parent.json'),P[:4])
        need(g.h==G13 and len(g.ns)==6281 and entry['previous_digest_matches']==7,'G13 root')
        g.edge(P,78,pick['ws'])
        exact=sum(g.includes(t,t.p) for t in target)
        # Recompose the parent from eight isolated White 8 and seven old White 6 graphs.
        merge=Merge();kids={}
        for w in self.options[P[:5]]:
            q=P[:5]+bytes([w])
            if q!=P:kids[w]=merge.add(self.old[raw(q)],q);continue
            white={}
            for v in pick['ws']:
                child=q+bytes([78,v]);white[v]=merge.add(sides[child],child)
            kids[w]=merge.glue(q,78,pick['ws'],white)
        merge.glue(P[:4],P[4],self.options[P[:5]],kids);merge.matches(g)
        return dict(target=dict(stats),exact=exact,normalized=len(target)-exact,merged_nodes=len(merge.memo),parent=entry)
    def session(self,out):
        sf=self.d/'session.json';vf=self.d/'verified.json';rf=self.d/'ranks.json'
        if not sf.exists():
            need(not vf.exists(),'missing session')
            return {}
        s=read(sf)
        need(s['base']==BASE and s['profile']==PROFILE and s['history'],'session identity')
        prev={};tot=[]
        for stage in s['history']:
            chosen=stage['selected'];pool={r['a']:r for r in stage['choices']}
            need(len(pool)==len(stage['choices'])==len(self.options) and
                 set(pool)=={a.hex() for a in self.options},'session candidate set')
            need(len(chosen)==8 and [bytes.fromhex(h)[:-1] for h in chosen]==[STEM+bytes([w]) for w in self.order],'opening order')
            totals=0;left=set();complete=set()
            for h,r in pool.items():
                a=bytes.fromhex(h)
                need(r['ws']==self.options[a] and r['left']==[m for m in r['ws'] if m in r['left']],'choice order',h)
                need(0<=r['fresh']<=r['tasks'] and r['cost']==r['fresh']+12*(r['tasks']-r['fresh']),'job cost',h)
                if h not in chosen:continue
                if not r['left']:complete.add(h[:-2])
                left.update(raw(a+bytes([m])) for m in r['left'])
                totals+=8-len(r['left'])
            need(stage['coverage']==totals and stage['missing']==len(left) and stage['closed']==len(complete),'stage coverage')
            stamps=stage['claims']
            need(set(stamps)==complete and all(stamps.get(h)==d for h,d in prev.items()),'stage roots')
            for h,d in stamps.items():
                need(h in out and out[h]['digest']==d and h+bytes([self.parents[hx(h)].ns[0]['black']]).hex() in chosen,'stage claim',h)
            prev=stamps;tot.append([totals,len(left),len(complete)])
        need(set(out)==set(prev),'missing or extra parent files')
        report=dict(rounds=len(tot),last=tot[-1],verified_roots=0)
        if vf.exists():
            v=read(vf)
            need(v['base']==BASE and v['profile']==PROFILE and v['claims']==prev and
                 v['trial']==sha256(sf.read_bytes()).hexdigest() and v['ranks']==sha256(rf.read_bytes()).hexdigest(),'verification receipt')
            orders=set()
            for h in prev:
                g=self.parents[hx(h)]
                for j,q in g.routes.items():
                    z=g.ns[j]
                    if 'white' in z:orders.add(raw(q+bytes([z['black']])))
            need(v['orders']==len(orders) and orders==self.reg.exported,'rank manifest incomplete')
            report.update(verified_roots=len(prev),verified_rank_keys=len(orders))
        return report
    def run(self):
        result=self.g13();out={}
        for f in sorted((self.d/'claims').glob('*.json')):
            p=hx(f.stem);g,info=self.parent(read(f),p)
            out[f.stem]=info
        result['claims']=out
        result['session']=self.session(out)
        opening=self.d/'opening.json'
        if opening.exists():
            g=Graph(read(opening),self.reg,STEM[:2]);g.edge(STEM[:2],STEM[2],self.order)
            merge=Merge();ch={w:merge.add(self.parents[STEM+bytes([w])],STEM+bytes([w])) for w in self.order}
            merge.glue(STEM[:2],STEM[2],self.order,ch);merge.matches(g)
            result['opening']=dict(nodes=len(g.ns),digest=g.h)
        result['rank_keys']=len(self.reg.used)
        result['without_external_rank']=len(self.reg.used-self.reg.book)
        result['referee_replayed']=False
        return result

def check(root):return Audit(root).run()
def check_parent(root,file):
    """Check one E11 parent without requiring the other files in the claim directory."""
    f=Path(file);c=read(f)
    return Audit(root).parent(c,hx(f.stem) if f.stem.startswith('704080') else path(c['graph']['path']))[1]
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',nargs='?',type=Path,default=Path(__file__).resolve().parent)
    args=ap.parse_args()
    root=args.root
    if not (root/'v68').is_dir() and (Path.cwd()/'v68').is_dir():root=Path.cwd()
    print(json.dumps(check(root),indent=2,ensure_ascii=False))
if __name__=='__main__':main()
