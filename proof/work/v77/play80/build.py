"""Build one self-contained web page from the verified archive or an unpacked copy.

    python3 -B build.py Renju-v80.zip Play-v80.html [--light]
"""
import argparse,base64,csv,hashlib,io,json,zipfile
from pathlib import Path
from collections import Counter
from contextlib import nullcontext
HERE=Path(__file__).resolve().parent
NAMES=('恒等','顺时针90°','旋转180°','顺时针270°','左右镜像','上下镜像','A15–O1镜像','A1–O15镜像')
def check(v,k):
    if not v:raise ValueError(k)
def point(a):
    x,y=ord(a[0])-65,15-int(a[1:]);check(0<=x<15 and 0<=y<15,a)
    return 15*y+x
def turn(i,k):
    x,y=i%15-7,i//15-7
    a,b=((x,y),(-y,x),(-x,-y),(y,-x),(-x,y),(x,-y),(y,x),(-y,-x))[k]
    return 112+a+15*b
def prepare(read,names):
    def csvs(prefix):
        files=[f for f in names if f.startswith(prefix)and f.endswith('.csv')and '/' not in f]
        check(files,prefix+'*.csv')
        return list(csv.reader(io.StringIO(read(max(files)).decode('utf-8-sig'))))[1:]
    pins=json.loads(read('work/v75/pins.json'))
    digest=hashlib.sha256(json.dumps(pins,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    check(digest=='9aafb5be820acfbb62cf08782a9a2feb6c528bbdfc37e983c8893fa92a08f64e','pins')
    physical={};reps={}
    for w,r,t,b,n,left,*_ in csvs('Physical-'):
        x=point(w);p=point(r);k=NAMES.index(t)
        check(turn(p,k)==x and x!=112 and x not in physical and int(n)+int(left)==222,'orbit '+w)
        physical[x]=[p,k,point(b),int(n)]
        if p==x:
            check(k==0,'source orientation');reps[x]=point(b)
    check(len(physical)==224 and len(reps)==35,'physical scope')
    for p,k,b,n in physical.values():check(turn(reps[p],k)==b and n==physical[p][3],'black 3')
    receipts={}
    for f in sorted(names):
        if f.endswith('.json')and 'results/' in f and not f.endswith(('.routes.json','.repeat.json')):
            raw=json.loads(read(f))
            if isinstance(raw,dict) and 'depths'in raw and 'sha256'in raw or f=='work/v76/results/verified.json':
                d=raw['sha256']
                check(not raw.get('unused') and (d not in receipts or receipts[d]==raw),'duplicate receipt')
                receipts[d]=raw
    volumes=[];claims={x:{}for x in reps};E11=point('E11')
    for f in sorted(names):
        if not f.endswith('.gz')or 'results/'not in f:continue
        raw=read(f);d=hashlib.sha256(raw).hexdigest()
        if d not in receipts:continue
        receipt=receipts.pop(d)
        vol=len(volumes);mir=f=='work/v76/results/proof76.json.gz'
        volumes.append(dict(path=f,hash=d,count=receipt['decisions'],mirror=mir,size=len(raw)))
        if mir:
            check(receipt['white4']==222 and receipt['opening']=='H8 E11 I7','E11')
            for x in range(225):
                if x not in (112,E11,128):claims[E11][x]=[vol,receipt['absolute_bound']]
            continue
        check(receipt['claims']==len(receipt['depths']),'coverage')
        for h,z in receipt['depths'].items():
            center,p,b,x=bytes.fromhex(h)
            check(center==112 and reps[p]==b and len({112,p,b,x})==4 and x not in claims[p] and 5<=z<=35 and z%2,h)
            claims[p][x]=[vol,z]
    check(not receipts,'missing volumes')
    for p,m in claims.items():check(len(m)==physical[p][3],'route count '+str(p))
    # E11's original receipt certifies a root-wide upper bound only.
    total=sum(v[3]for v in physical.values())
    return dict(physical=physical,volumes=volumes,claims=claims,pins=pins,names=NAMES,
                total=total,full=sum(v[3]==222 for v in physical.values()))
def build(source,target,light=False):
    check(source.resolve()!=target.resolve(),'destination')
    with (nullcontext(None) if source.is_dir() else zipfile.ZipFile(source))as z:
        if z:read=z.read;names=set(z.namelist())
        else:
            read=lambda f:(source/f).read_bytes()
            names={f.relative_to(source).as_posix()for f in source.rglob('*')if f.is_file()}
        data=prepare(read,names);data['light']=light
        page=(HERE/'page.html').read_text()
        for term,value in [('MANIFEST',json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('<','\\u003c')),('ENGINE',(HERE/'engine.js').read_text()),('BROWSER',(HERE/'app.js').read_text())]:
            check(page.count('@@'+term+'@@')==1,term)
            page=page.replace('@@'+term+'@@',value)
        before,after=page.split('@@BOOKS@@')
        with target.open('wb')as out:
            out.write(before.encode())
            if not light:
                for i,v in enumerate(data['volumes']):
                    out.write(('<script id="vol'+str(i)+'" type="application/octet-stream">').encode())
                    body=read(v['path']);check(hashlib.sha256(body).hexdigest()==v['hash'],'source changed')
                    out.write(base64.b64encode(body));out.write(b'</script>\n')
            out.write(after.encode())
    print('volumes',len(data['volumes']),'routes',data['total'],'complete',data['full'],'bytes',target.stat().st_size)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('target',type=Path)
    parser.add_argument('--light',action='store_true',help='Read the matching local zip in the browser.')
    args=parser.parse_args();build(args.source,args.target,args.light)
