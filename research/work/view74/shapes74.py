"""Share identical tactical strategies for display. Source certificates are authoritative.
Each cache file is keyed by the digest of a single folded graph. No cache reuse across graph edits.
"""
from pathlib import Path
import ctypes as C,sys,hashlib,json,gzip,time,os,tempfile,multiprocessing as mp,argparse
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v73'))
from short70 import lib,VERSION,encoded
from independent70 import require
def sha(raw):return hashlib.sha256(raw).hexdigest()
class Shapes:
    def __init__(self):
        self.id={};self.data=[]
    def put(self,s):
        v=self.id.get(s)
        if v is not None:return v
        v=self.id[s]=len(self.data);self.data.append(s)
        return v
    def pack(self,z):
        b,d,f=z['b'],z['d'],z['f'];w=z['w']
        if f==-3:
            els={int(k):self.pack(c) for k,c in w.items()}
            default=els[225]
            flat=[b,d,f,default]
            for m,v in els.items():
                if v!=default:flat.extend((m,v))
            # Every stored response is either an exact template edge or the default.
            require(not z['wins'] and {m:v for m,v in els.items() if v!=default}==dict(zip(flat[4::2],flat[5::2])),'bad exception table')
            return self.put(tuple(flat))
        elif f>=0:
            require(z['wins']==[f] and len(w)==1,'bad forced edge')
            return self.put((b,d,f,self.pack(w[str(f)])))
        require(not w and ((f==-2 and d==1 and not z['wins']) or (f==-1 and d==3 and len(z['wins'])>=2)),'invalid tactical leaf')
        return self.put((b,d,f,*z['wins']))
    def merge(self,chunk):
        links=[]
        for item in chunk:
            b,d,f=item[:3]
            if f==-3:
                item[3]=links[item[3]]
                for i in range(5,len(item),2):item[i]=links[item[i]]
            elif f>=0:item[3]=links[item[3]]
            links.append(self.put(tuple(item)))
        return links
def raw_witness(t):
    p=bytes.fromhex(t['p'])
    raw=lib.probe10(p,len(p),t['limit'],t['budget'],t['mode'],t['hint'],1,t['locked'])
    head,tag,body=raw.partition(b',"proof":')
    require(tag and body[-1:]==b'}' and t['mate10']==VERSION and sha(body[:-1])==t['digest'],'regenerated witness changed')
    z=json.loads(body[:-1])
    require(z['b']==t['b']==t['locked'] and z['d']==t['d'],'root change')
    return z
def process(job):
    fold,expect,cache=job
    start=time.monotonic()
    f=cache/(expect+'.gz')
    if f.exists():return dict(skip=1)
    raw=fold.read_bytes();require(sha(raw)==expect,'wrong fold '+str(fold))
    d=json.loads(gzip.decompress(raw))
    s=Shapes();roots={}
    for id,node in d['nodes'].items():
        if 'short' in node:
            t=node['short']
            roots[id]=s.pack(raw_witness(t))
    require(len(roots)==d['stats'].get('short',0),'short count')
    item=dict(format='shapes74-1',hash=expect,rows=s.data,roots=roots)
    payload=gzip.compress(encoded(item),compresslevel=3,mtime=0)
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as temp:temp.write(payload)
    os.replace(temp.name,f)
    return dict(file=fold.name,bytes=len(payload),seconds=round(time.monotonic()-start,3),shapes=len(s.data),roots=len(roots))
def prepare(active,folds,cache,jobs=3):
    cache.mkdir(exist_ok=True,parents=True)
    todo=[]
    for h,source,digest in active:
        fold=next((d/(h+'.json.gz') for d in folds if (d/(h+'.json.gz')).is_file()),None)
        require(fold is not None,'missing fold '+h)
        todo.append((fold,digest,cache))
    todo.sort(key=lambda j:-j[0].stat().st_size)
    start=time.monotonic();done=0;bytes_=0;count=0;shapes=0
    with mp.get_context('fork').Pool(jobs) as pool:
        for report in pool.imap_unordered(process,todo,chunksize=1):
            if 'skip' in report:continue
            done+=1;count+=report['roots'];shapes+=report['shapes'];bytes_+=report['bytes']
            if done%15==0 or report['roots']>2200:print('progress',done,count,bytes_,round(time.monotonic()-start,2),flush=True)
    print('shapes74 new',done,'new leaves',count,'shapes',shapes,'bytes',bytes_,'seconds',round(time.monotonic()-start,3),flush=True)
def integrate(active,folds,cache,out):
    shapes=Shapes();table={}
    # build74 reports the original node within each source only when full expansion is enabled.
    for h,source,digest in active:
        data=json.loads(gzip.decompress((cache/(digest+'.gz')).read_bytes()))
        require(data['hash']==digest and data['format']=='shapes74-1','cache mismatch')
        remap=shapes.merge(data['rows'])
        for k,r in data['roots'].items():
            table[h,int(k)]=remap[r]
    for z in out['rows']:
        if z[0]==3:
            h,i=z.pop()
            t=table.pop((h,i));shape=shapes.data[t]
            require(shape[0]==z[1] and shape[1]==z[2],'shape mismatch')
            z.append(t)
    require(not table,'dangling short roots')
    out['strategies']=shapes.data
    print('distinct tactical templates',len(shapes.data),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--viewer',type=Path,default=HERE/'viewer74.json')
    ap.add_argument('--folds',nargs='+',type=Path,default=[HERE.parent/'fold74/results'])
    ap.add_argument('--cache',type=Path,default=HERE/'strategy-cache')
    ap.add_argument('--jobs',type=int,default=3)
    ap.add_argument('--only',type=str)
    args=ap.parse_args()
    active=json.loads(args.viewer.read_bytes())['active']
    if args.only:active=[r for r in active if r[0]==args.only]
    prepare(active,args.folds,args.cache,args.jobs)
