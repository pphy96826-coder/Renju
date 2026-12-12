"""Capture committed records only. Immutable gzip payloads are copied only after metadata publication."""
from sweep46 import *
import shutil,status46
def capture(dest):
    dest.mkdir(exist_ok=False)
    def copy(f,d):
        d.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(f,d)
        require(sha(d.read_bytes())==sha(f.read_bytes()),'changed '+str(f))
    stamp=time.time()
    audit=status46.status()
    require(audit['round']==10 and not audit['errors'] and len(audit['roots'])==4,'driver')
    atomic(dest/'status.json',audit)
    with (OUT/'join.lock').open('a') as lock,(M/'install.lock').open('a') as inner:
        fcntl.flock(lock,fcntl.LOCK_EX)
        fcntl.flock(inner,fcntl.LOCK_EX)
        for folder in [PROOFS,M]:
            for f in folder.glob('*.json'):
                z=read(f);obj=f.with_suffix('.json.gz')
                if z['via']=='E6 v45':obj=E6/'I6-compact.json.gz'
                require(sha(obj.read_bytes()).hex()==z.get('raw',z.get('sha256')),'stale data')
                copy(obj,dest/folder.name/(f.name+'.gz'))
                copy(f,dest/folder.name/f.name)
        for name in ['map-*.json','receipts/*.json','*.json','src/*.*','input.sha256','residual/*.json']:
            for f in OUT.glob(name):
                if f.is_file() and f.suffix!='.new':copy(f,dest/f.relative_to(OUT))
        for f in (OUT/'r10').glob('*.json'):copy(f,dest/'r10'/f.name)
        for f in (A/'r9').glob('*.json'):copy(f,dest/'r9'/f.name)
        copy(E6/'complete.json',dest/'lineage'/'complete.json')
        for name in ('flank46','side46','close10','last46','back','g4','g4main','j4','resid1','resid2','resid3','flip4','flip1','rotate46','normalized','finalf5','small46','lastg4','repair-f5','nextfork46','extract','match46','st-test','smoke10','stitch1','stitch2','stitch3','stitch4','stitch5','stitch6','batch46','join1','join2','f9','scout46','counter','d7','f6','h11','i6','h5','h5alt','g6alt','d7alt','cross','d11','e10','g5','thin','prime','deeper','third','finish-cross','tactics'):
            f=OUT/(name+'.log')
            if f.is_file() and not (dest/f.name).exists():(dest/f.name).write_text(f.read_text().replace(str(OUT.parent.parent.parent),'$ROOT'))
        events=[]
        for line in (OUT/'round10.log').read_text().splitlines():
            if line.startswith('{') and line.endswith('}'):
                try:v=json.loads(line)
                except ValueError:continue
                if v['event'] in ('v44-relay','v44-relay-job','v46-ready','width21-branch','width-continue'):events.append(v)
        atomic(dest/'events.json',events)
    files={str(f.relative_to(dest)):sha(f.read_bytes()).hex() for f in dest.rglob('*') if f.is_file()}
    atomic(dest/'seal.json',dict(files=files,capture=stamp,utc=audit['utc'],n=len(files),judge=read(OUT/'scan.json')['judge']))
    print(audit['utc'],len(files),'OK',flush=True)
if __name__=='__main__':capture(OUT/sys.argv[1])


