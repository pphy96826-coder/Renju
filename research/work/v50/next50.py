from and50 import *
if __name__=='__main__':
    labels=['first','second','probe10','probe12']
    for d in (12,14,16):
        checks()
        batch='probe'+str(d+2);name='stage'+str(d)
        if not (U/name/'index.json').exists():wave(labels,name,batch if d<16 else None,95,14,2150,12)
        if not (U/batch/'summary.json').exists():break
        labels.append(batch)
    print('DONE',name,flush=True)
