"""Build a disposable v59 cache from a complete historical reconstruction. No combining it with live jobs."""
from pathlib import Path
import sys
HOME60=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HOME60.parent/'solver-v59'/'src'))
from reload59 import *
import plan55,io,pickle
S59=HOME59/'result'
DB60=HOME60/'order.sqlite'
def live60():return live59() and not (HOME60/'STOP').exists()
def guard60():
    guard59();require(live60(),'stop')
def save60(name,data,meta):
    target=HOME60/(name+'.dat')
    raw=pickle.dumps(data,5);target.with_suffix('.tmp').write_bytes(raw);target.with_suffix('.tmp').replace(target)
    atomic(HOME60/(name+'.json'),dict(profile=ident8(),digest=sha(raw).hex(),**meta))
def build():
    guard60()
    require((HOME59/'joint.json').exists() and not (HOME60/'base.json').exists(),'not ready')
    start=time.monotonic();f=restore59()
    doc=read(HOME59/'joint.json')
    require(doc['base']==HASH58 and doc['labels']==['joint-issued'] and len(doc['inputs'])==8,'incomplete')
    resolved=apply(f,[str(HOME59/'joint-issued')])
    coverage=cover_actual(f)
    record=dict(source=sha((HOME59/'joint.json').read_bytes()).hex(),base=HASH58,roots=len(f.maximal),parents=len(f.ready),missing=len(f.frontier()),gaps=len(f.gaps),closed=len(resolved))
    print('REPLAYED',record,time.monotonic()-start,flush=True)
    before=time.monotonic()
    save60('base',{k:getattr(f,k) for k in ('paths','actions','source','ordered','rank','trees')},record)
    print('SAVED',time.monotonic()-before,flush=True)
    from history60 import history
    history(f,record)
if __name__=='__main__':build()
