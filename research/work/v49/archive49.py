"""Immutable width-four gate and constituent receipts. Check every old rank prefix."""
from finish49 import *
from bench48 import split
import shutil
DEST=J/'gate49'
def archive():
    m=read(J/'r14/manifest.json');phase=m['phases']['4'];gname=phase['receipt']
    gate=V.checked_bytes(MAIN/gname)
    require(phase['complete'] and phase['root_reps']==m['root_order'][:4]==[97,96,82,81]==gate['orbit_representatives'],'wrong phase')
    require(gate['scope']==m['scope']==V.PHASE_SCOPE and gate['width']==4 and gate['max_ply']==35 and bytes(gate['root'])==V.H,'gate')
    DEST.mkdir(exist_ok=True)
    def copy(name):
        f=MAIN/name;t=DEST/name
        if t.exists():require(f.read_bytes()==t.read_bytes(),'different receipt')
        else:shutil.copyfile(f,t)
        return V.checked_bytes(t)
    copy(gname)
    doc=dict(profile=corekey().hex(),driver=sha(Path(V.__file__).read_bytes()).hex(),judge=sha(Path('course-proof').read_bytes()).hex(),gate=gname,roots={},shards=[],utc=time.strftime('%F %T UTC',time.gmtime()))
    for a in phase['root_reps']:
        q=V.H+bytes([a]);h=q.hex();t=phase['results'][h];n=t['receipt']
        require(t['closed'] and gate['receipts'][str(a)]==n,'link')
        z=copy(n);g=z['graph'];s=g['nodes'][0];rs=z['ranks'];keys=required(V,g)
        require(z['width']==4 and z['max_ply']==35 and z['scope']==gate['scope'] and bytes(g['path'])==q and len(g['nodes'])==t['checks'],'child')
        prev=read(RAW/(h+'-progress.json'))['ranks']
        current=read(MAIN/(h+'-progress.json'))['ranks']
        require(all(current[k][:len(v)]==v for k,v in prev.items()) and all(rs[k][:4]==current[k][:4]==v for k,v in keys.items()),'rank regression')
        require(all(current[k][:len(v)]==v for k,v in rs.items()),'receipt rank')
        delta={k:v for k,v in current.items() if prev.get(k)!=v}
        atomic(DEST/(h+'-delta.json'),delta)
        identity=validate(g,keys,corekey(),35).hex()
        if h==h9:require(identity==read(RELEASE/'sliced.json')['hash'],'wrong H9')
        parts=[]
        for w in s['order']:
            sub=split(g,w);path=seq(bytes(sub['path']));key=validate(sub,required(V,sub),corekey(),35).hex()
            part=dict(path=path,nodes=len(sub['nodes']),digest=key)
            parts.append(part);doc['shards'].append(part)
        d=dict(path=seq(q),nodes=len(g['nodes']),digest=identity,black=co(s['black']),order=seq(s['order']),used=len(keys),stored=len(rs),before=len(prev),active=len(current),delta=len(delta),overlap=sum(p['nodes'] for p in parts)+1-len(g['nodes']))
        doc['roots'][h]=d;print('ROOT',h,d,flush=True)
    atomic(DEST/'index.json',doc);print('ARCHIVED',sum(x['nodes'] for x in doc['roots'].values()),gname,flush=True)
if __name__=='__main__':archive()

