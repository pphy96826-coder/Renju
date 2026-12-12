"""Read a single already replayed release and group White nodes by the entire board."""
import base64,gzip,hashlib,json,re,sys
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
ART=HERE.parents[1]/'outputs'
OUT=HERE/'results'
SOURCE="9301d1d47acce45d500619e3029c8462885f2d5b3b31f8fe1a6430f353236af5"
sys.path.append(str(HERE.parent/'math_proof'))
from reference import ALL,judge,bits,FIVE,OK
def need(cond,msg):
    if not cond:raise ValueError(msg)
def mask(p):
    return sum(1<<v for v in p)
def cells(x):
    return chr(65+x%15)+str(15-x//15)
def seq(p):return ' '.join(map(cells,p))
def colored(p):
    return bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2]))
def near(i,j):
    x,y=abs(i%15-j%15),abs(i//15-j//15)
    return max(x,y)<=3 or max(x,y)==4 and min(x,y) in (0,4)
Z=[mask(j for j in range(225) if near(i,j))for i in range(225)]
def area(p):
    a=0
    for v in p:a|=Z[v]
    return a&~mask(p)
def read(path):
    b=Path(path).read_bytes()
    return json.loads(gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b)
def write(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    b=json.dumps(obj,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
    if path.suffix=='.gz':b=gzip.compress(b,compresslevel=4,mtime=0)
    tmp=path.with_name(path.name+'.tmp');tmp.write_bytes(b);tmp.replace(path)
def release():
    b=(ART/'Tree-v74.html').read_bytes()
    need(hashlib.sha256(b).hexdigest()==SOURCE,'v74 source digest, replay first')
    d=json.loads(gzip.decompress(base64.b64decode(re.search(rb"atob\('([^']+)'",b)[1],validate=True)))
    need(d['meta']['pending']==0 and d['meta']['solved4']==64,'missing source')
    return d
def attacks(z,strategies):
    if z[0]==1:return bytes(z[3])
    if z[0]==2:return bytes([z[1]])
    if z[0]!=3:return b''
    i=z[5];out=[]
    for _ in range(6):
        item=strategies[i];b,d,f=item[:3]
        if f<-2:return b''
        out.append(b)
        if f<0:return bytes(out)
        i=item[3]
    raise ValueError('short cycle')
class Origin:
    def __init__(self):
        self.data=release()
        rows=self.data['rows'];st=self.data['strategies']
        self.rows=rows;self.st=st
        self.parents={};self.paths={};self.byrow={};self.ranks={};self.variants=set()
        self.donors=defaultdict(dict);self.short=defaultdict(dict)
        self.choices=defaultdict(dict)
        self.leaf={};self.leaf_paths={}
        seen={}
        def walk(p,i):
            k=colored(p)
            if i in seen:
                need(seen[i]==k,'transposition drift');return
            seen[i]=k;z=rows[i]
            if z[0] not in (0,5):
                need(z[0] in (1,2,3) and len(p)+z[2]<=35,'untrusted leaf')
                self.leaf_paths.setdefault(k,p)
                if k not in self.leaf or rows[self.leaf[k]][2]>z[2]:self.leaf[k]=i
                return
            a=p+bytes([z[1]]);h=colored(a);ws=z[3]
            need(len(set(ws))==len(ws)==len(z[4])==8 and not set(ws)&set(a),'rank')
            old=self.ranks.setdefault(h,ws)
            need(set(ws)==set(old),'different membership')
            if ws!=old:self.variants.add(h)
            self.byrow[i]=h
            self.parents.setdefault(h,a)
            self.choices[k][a[-1]]=h
            self.paths.setdefault(k,p)
            for w,j in zip(ws,z[4]):
                line=attacks(rows[j],st)
                if line:self.donors[h].setdefault(line,j)
                if rows[j][0]==3:self.short[h].setdefault(rows[j][5],(w,j))
                walk(a+bytes([w]),j)
        for r in self.data['roots']:walk(bytes(r['p']),r['id'])
        need(len(self.parents)==39506 and len(seen)==len(rows),'different graph')
        self.order=sorted(self.parents,key=lambda k:(-len(k),k))
        self.ids={k:i for i,k in enumerate(self.order)}
    def pool(self,h):return sorted(self.donors[h],key=lambda x:(len(x),x))
if __name__=='__main__':
    f=Origin()
    print('parents',len(f.order),'decisions',len(f.choices),'alternates',Counter(map(len,f.choices.values())))
    print('pools',Counter(len(f.donors[h])for h in f.order))
    print('max',max(len(f.short[h])for h in f.order))
    print('leaves',len(f.leaf),'different order',len(f.variants))
