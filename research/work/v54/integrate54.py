"""Finish only when all workers have reported. Keep the earlier joint-only snapshot untouched."""
from seal54 import *
def main():
    f=restore54()
    for _ in range(110):
        guard54()
        if 'END FOCUS' in (HOME54/'focus2.log').read_text():break
        time.sleep(4)
    else:raise RuntimeError('focus not finished')
    x=read(HOME54/'joint.json');extra=read(HOME54/'focus.json')
    require(x['base']==extra['base']==HASH53 and x['labels']==['joint-issued'],'sources')
    labels=x['labels']+extra['labels']
    supplements(f)
    print('CANDIDATES',labels,flush=True)
    commit(f,'integrated',labels)
    atomic(HOME54/'sealed-integrated.json',dict(release='integrated',base=HASH53,sha256=sha((HOME54/'integrated/delta.json').read_bytes()).hex()))
if __name__=='__main__':main()
