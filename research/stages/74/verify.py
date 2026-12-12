"""Inspect a frozen v74 export without changing source files or presentation receipts."""
import argparse,base64,gzip,hashlib,json,re,shutil,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
V=HERE/'work/view74'
PAGE=V/'full'
def demand(value,message):
    if not value:raise ValueError(message)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def call(*args):
    print('>',*map(str,args[:2]),flush=True)
    subprocess.run([sys.executable,'-B',*map(str,args)],cwd=HERE,check=True)
def payload(f):
    raw=re.search(rb"atob\('([^']+)'",f.read_bytes()).group(1)
    return gzip.decompress(base64.b64decode(raw,validate=True))
def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('--full',action='store_true',help='Also build and replay all original and folded certificates.')
    ap.add_argument('--rebuild',action='store_true',help='Also replay all evidence and rebuild the page in a temporary directory.')
    ap.add_argument('--manifest',action='store_true',help='Check archive file hashes only.')
    ap.add_argument('-j','--jobs',type=int,default=4)
    opt=ap.parse_args()
    demand(1<=opt.jobs<=64,'workers')
    files={}
    for line in (HERE/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        h,f=line.split('  ',1)
        demand(f not in files and (HERE/f).resolve().is_relative_to(HERE) and sha(HERE/f)==h,'file digest '+f)
        files[f]=h
    print('File checksums verified',len(files),flush=True)
    if opt.manifest:return
    info=json.loads((PAGE/'viewer74.json').read_bytes())
    with tempfile.TemporaryDirectory(prefix='renju-check-') as td:
        t=Path(td)
        for name in ('Tree-v74.html','viewer74.json'):shutil.copyfile(PAGE/name,t/name)
        call('work/view74/link74.py')
        call('work/view74/check_full74.py','--dir',t)
        expected=json.loads((PAGE/'checked_full74.json').read_bytes())
        demand(json.loads((t/'checked_full74.json').read_bytes())==expected,'strategy recovery mismatched')
        if opt.full or opt.rebuild:
            subprocess.run(['sh','work/v73/build.sh'],cwd=HERE,check=True)
            call('work/v73/independent70.py','--selftest')
            call('work/v73/edges70.py','work/v73/libmate10.so')
            call('work/fold74/audit_live.py','work/view74/full/viewer74.json','-j',opt.jobs,'-o',t/'audit.json')
            result=json.loads((t/'audit.json').read_bytes())
            demand(not result['cached'] and result['replayed']==len(info['active']),'source replay incomplete')
            sample=json.loads((HERE/'example.json').read_bytes())
            if sample:
                call('work/fold74/witness74.py',sample['file'],sample['node'],'-o',t/'leaf.json')
                call('work/v73/independent70.py',t/'leaf.json')
        if opt.rebuild:
            out=t/'rebuilt'
            call('work/view74/build_full74.py','--jobs',opt.jobs,'--stamp',info['stamp'],'--cache',t/'cache','--out',out)
            current=json.loads((out/'viewer74.json').read_bytes())
            demand({k:v for k,v in current.items() if k!='html'}=={k:v for k,v in info.items() if k!='html'},'rebuilt index changed')
            demand(payload(out/'Tree-v74.html')==payload(PAGE/'Tree-v74.html'),'page content changed')
            print('Reconstructed entire page data. HTML file digest identical:',sha(out/'Tree-v74.html')==info['html'])
    m=info['meta'];print('OK',m['solved2'],'/8 openings,',m['solved4'],'/64 routes,',m['pending'],'pending.')
if __name__=='__main__':run()
