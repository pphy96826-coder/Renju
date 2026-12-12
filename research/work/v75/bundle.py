"""Offline release. Explicit dependency list excludes logs, binaries and server data."""
from pathlib import Path
import zipfile,json,hashlib
here=Path(__file__).resolve().parent
root=here.parents[1];work=here.parent
art=root/'outputs'
def build(pre=False):
    files=[]
    for d in (here,here/'cost',here/'kill',here/'transfer',here/'results'):
        for pat in ('*.md','*.py','*.c','*.cpp','*.sh','*.json','*.json.gz','*.html'):
            files.extend(v for v in d.glob(pat) if not v.name.startswith("."))
    files.extend(work/'math_proof'/n for n in ('reference.py','cover.c','transfer.py'))
    files.extend(work/'v73'/n for n in ('mate10.cpp','rules.c','rules.h','forbidden.c','remaining.csv','short70.py','witness73.cpp','build.sh'))
    files.extend(work/'bundle60'/'v74'/d/'scores.json' for d in json.loads((here/'cost/ranked.json').read_bytes())['inputs'])
    files.extend(art/n for n in ('Tree-v74.html','Viewer-v74.json'))
    if not pre:
        files.extend(art/n for n in ('Renju-v75.md','Remaining-v75.csv','Tree-v75.html'))
        for d in ('audit.json','frontier.json.gz','combined.json','paired.json.gz'):
            assert here/'results'/d in files
    out=art/'Renju-v75.zip' if not pre else here/'check.zip'
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for file in sorted(files):z.write(file,str(file.relative_to(root)))
        if not pre:z.writestr('README.md',(here/'README.md').read_bytes())
        hashes=[hashlib.sha256(z.read(n)).hexdigest()+'  '+n for n in z.namelist()]
        z.writestr('SHA256SUMS','\n'.join(hashes)+'\n')
    with zipfile.ZipFile(out)as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        print(len(z.namelist()),out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    import sys
    build('--pre' in sys.argv)
