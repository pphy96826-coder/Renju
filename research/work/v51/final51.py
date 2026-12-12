"""Produce a complete v51 delta, retaining every earlier registered proof."""
from seal51 import *
def finalize(name):
    guard()
    family=read(HOME51/'family.json');repair=read(HOME51/'repair.json')
    require(len(family['labels'])==15 and repair['prior']==family['labels'][:len(repair['prior'])],'unfinished or different targets')
    labels=family['labels']+repair['labels']
    stages=['early-stage7']
    for j in range(3):
        path=HOME51/f'late-stage{j}'/'index.json'
        if path.exists() and not read(path)['todo']:
            stages.append(path.parent.name);break
    print('INPUTS',len(labels),stages,flush=True)
    f=fast51()
    seal(f,name,labels,stages)
if __name__=='__main__':finalize(sys.argv[1])
