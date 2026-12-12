"""Derive the compilation plan only from the pinned, public proof tree."""
import hashlib
import json
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
D=P/'cache'
D.mkdir(exist_ok=True)
sys.path.insert(0,str(P.parent/'tools'))
from integrity import PROOF,MANIFEST,check
sys.path.insert(0,str(PROOF/'work/v77/play80'))
from build import prepare

if __name__=='__main__':
    names=check()
    read=lambda f:(PROOF/f).read_bytes()
    m=prepare(read,names)
    if m['total']!=49728 or m['full']!=224:
        raise ValueError('expected a completed v80 proof')
    m['sha256']=MANIFEST
    roots=[[]for v in m['volumes']]
    for w,c in m['claims'].items():
        b=m['physical'][w][2]
        for x,(i,d)in c.items():roots[i].append((w,b,x,d))
    plan=[str(len(m['pins']))]
    for h,b in m['pins'].items():plan.append(f'{h} {b}')
    plan.append(str(len(roots)))
    for i,v in enumerate(m['volumes']):
        f='vol%d.gz'%i
        data=read(v['path'])
        if hashlib.sha256(data).hexdigest()!=v['hash']:
            raise ValueError(v['path'])
        (D/f).write_bytes(data)
        plan.append('%s %d %d %d'%(f,v['mirror'],v['count'],len(roots[i])))
        plan.extend(' '.join(map(str,c))for c in sorted(roots[i]))
    (D/'plan.txt').write_text('\n'.join(plan)+'\n')
    (D/'manifest.json').write_text(json.dumps(m,ensure_ascii=False))
    print(len(roots),sum(map(len,roots)),m['total'],sum(v['count']for v in m['volumes']))
