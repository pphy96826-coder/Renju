"""Immutable round-6 audit and consistent online graph backup. Does not touch the live checkpoints."""
from schedule44 import *
import export43 as E
def main():
    rows=[json.loads(line) for line in (D/'round6.log').read_text().splitlines() if line.startswith('{') and line.endswith('}')]
    guard=read(C.STATE);m=read(MAIN/'manifest.json')
    require(next43.can_resume(guard,m,6) and not C.stats()['error'],'not orderly')
    before,=Y.glob('before-6-*')
    hashes=read(before/'hashes.json')
    require(all(sha((before/k).read_bytes()).hex()==v for k,v in hashes.items()),'backup')
    require(not any(z.get('event')=='width28-worker-transport' for z in rows),'transport')
    out=dict(utc=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime()),preflight_hashes=len(hashes),width=m['width'],
             gate2=m['phases']['2']['complete'],gate4=m['phases']['4']['complete'],state=guard['state'],roots={})
    for h in ROOTS:
        root=seq(bytes.fromhex(h));data=[x for x in rows if x.get('root')==root]
        def one(evt):return next(a for a in data if a['event']==evt)
        a=read(before/'width-v21'/(h+'-progress.json'))
        b=read(MAIN/(h+'-progress.json'))
        require(all(b['ranks'].get(k,[])[:len(v)]==v for k,v in a['ranks'].items()),'prefix changed')
        tasks=[z for z in data if z['event']=='v44-dfpn']
        require(tasks[0]['one_gap'] and read(D/'smoke.json')['parts'][h]['first']==tasks[0]['path'],'priority')
        out['roots'][h]=dict(root=root,closed=one('width21-branch')['closed'],visits=one('width21-branch')['visits'],
                  retained=True,ranks_before=len(a['ranks']),ranks_after=len(b['ranks']),last_open=b['hole'],
                  cache=one('v44-cache')['counts'],stats=one('graph43-end')['stats'],tasks=tasks)
    atomic(D/'run6.json',out)
    E.Y=D/'end-6';E.Y.mkdir(exist_ok=True)
    f=E.Y/'checkpoint'
    if not f.exists():snapshot(f)
    require(all(sha((f/k).read_bytes()).hex()==v for k,v in read(f/'hashes.json').items()),'end backup')
    E.export()
    print('ROUND6',[(k,v['ranks_after']-v['ranks_before'],v['cache']) for k,v in out['roots'].items()])
if __name__=='__main__':
    with (V.L.W/'supervisor.lock').open('a+') as lock,(V.L.W/'run.lock').open('a+') as guard,(Y/'zones.lock').open('a+') as zz:
        for f in (lock,guard,zz):fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(ok(),'stop');main()
