"""Run the bundled book in Node, separately from any browser UI."""
import argparse
from pathlib import Path
import subprocess
import hashlib
P=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--lines',action='store_true')
parser.add_argument('--cross',action='store_true')
parser.add_argument('--case',action='store_true')
a=parser.parse_args()
if not (a.lines or a.cross or a.case):a.lines=True
raw=P/'cache/policy.bin'
if not raw.is_file():raise SystemExit('Run make site first')
if hashlib.sha256(raw.read_bytes()).hexdigest()!='21f0c8b18f43e6bc501d577aded789bfed6b76fa2b10842db0ae056f8e1b6081':
    raise ValueError('unexpected DAG bytes')
base=(P/'web/rules.js').read_text()+'\n'+(P/'web/policy.js').read_text()+'\n'
def run(name):
    src=(P/(name+'.js')).read_text()
    if name in ('cross','case'):
        src=src.replace('/* INSERT_V80_READER */',(P.parent/'proof/work/v77/play80/engine.js').read_text())
    dest=P/'cache'/(name+'.cjs')
    dest.write_text(base+src)
    subprocess.run(['node',str(dest)],cwd=P,check=True)
if a.lines:run('testengine')
if a.cross:run('cross')
if a.case:run('case')
