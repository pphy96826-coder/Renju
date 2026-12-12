"""Restore a frozen search stage, without modifying the published sources."""
from argparse import ArgumentParser
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from integrity import ROOT, PROOF, check

RESEARCH=ROOT/'research'
FROZEN=('74','75','76')

def restore(version,dest):
    stage=RESEARCH/'stages'/version
    expected={}
    for line in (stage/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1)
        p=Path(name)
        if p.is_absolute() or '..'in p.parts or name in expected:
            raise ValueError('bad path '+name)
        source=next((root/name for root in [stage,RESEARCH,PROOF] if (root/name).is_file()),None)
        if not source or source.is_symlink() or hashlib.sha256(source.read_bytes()).hexdigest()!=h:
            raise ValueError('changed input '+name)
        expected[name]=source
    for name,source in expected.items():
        path=dest/name
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,path)
    shutil.copyfile(stage/'SHA256SUMS',dest/'SHA256SUMS')
    print('PASS v'+version,len(expected),'files',flush=True)

def workspace(dest):
    # Only data and sources. A user who ran an earlier build may have .so
    # objects or absolute local paths in temporary output. Do not copy them.
    for name in check():
        if not name.startswith('work/'):continue
        path=dest/name
        path.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(PROOF/name,path)
    for part in ['work','outputs']:
        shutil.copytree(RESEARCH/part,dest/part,dirs_exist_ok=True,
            ignore=shutil.ignore_patterns('*.so','*.o','*.pyc','__pycache__','.DS_Store'))
    for f in (PROOF/'results').iterdir():
        if f.name.endswith(('.json','.json.gz')):
            target=dest/'results'/f.name
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(f,target)

def replay(version,folder,jobs):
    commands={'74':['python3','-B','verify.py','--full','-j',str(jobs)],
              '75':['sh','work/v75/replay.sh',str(jobs)],
              '76':['sh','work/v76/replay.sh',str(jobs)]}
    subprocess.run(commands[version],cwd=folder,check=True)

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('version',nargs='?',choices=FROZEN+('work',),default='work')
    p.add_argument('--verify',action='store_true',help='replay one of v74, v75, v76 in a temporary directory')
    p.add_argument('--out',type=Path)
    p.add_argument('-j','--jobs',type=int,default=int(os.environ.get('JOBS','4')))
    opts=p.parse_args()
    if not 1<=opts.jobs<=64:p.error('use 1–64 workers')
    v=opts.version
    if opts.verify and (v not in FROZEN or opts.out):
        p.error('--verify accepts one snapshot version and no --out')
    if opts.verify:
        with tempfile.TemporaryDirectory(prefix='renju-v'+v+'-') as d:
            restore(v,Path(d))
            replay(v,Path(d),opts.jobs)
        return
    dest=opts.out or ROOT/'build'/('history' if v=='work'else 'v'+v)
    if dest.exists():p.error('destination exists; select a new --out')
    dest.mkdir(parents=True)
    if v=='work':workspace(dest)
    else:restore(v,dest)
    print('created',dest)

if __name__=='__main__':main()
