"""Checkpoint the detached run. Activate only the verified candidate and leave formal state alone."""
from pathlib import Path
import time,sys,subprocess,json
D=Path(__file__).resolve().parent
home=D.parent
for i in range(200):
    if (home/'STOP').exists():raise RuntimeError('stopped')
    if (home/'joint.json').exists():break
    if 'Traceback' in (home/'advance65.log').read_text():raise RuntimeError('batch failed')
    time.sleep(2)
else:raise RuntimeError('not finished')
if not json.loads((home/'joint-issued'/'plan.json').read_text())['tasks']:raise RuntimeError('no claims')
for name,options in [('seal65',[]),('reload65',['activate'])]:
    with (home/(name+'.log')).open('x') as log:
        subprocess.run([sys.executable,'-B','-u',str(D/(name+'.py'))]+options,stdout=log,stderr=subprocess.STDOUT,check=True)
print('FINISHED')


