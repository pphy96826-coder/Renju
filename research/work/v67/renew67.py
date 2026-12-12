"""Fresh load of all v67 trials. Verify all new nodes before preparing a candidate replacement."""
from convert67 import *
import shutil
def run():
    f=begin()
    guard()
    for _ in range(150):
        if (D67/'finished.json').exists():break
        time.sleep(1)
    labels=read(D67/'finished.json')['labels']
    src=restore(f,labels)
    left,acts=connect(f,src,approved(),'certify')
    old=read(D67/'converted-J7.json')
    p=bytes.fromhex(old['p']);a=p+bytes([old['b']])
    require(old['claim'] and not old['left'],'not ready')
    r=old['claim'];g=r['graph'];regs=required(V,g)
    require(validate8(g,regs,repair8.profile,35).hex()==r['digest'] and bytes(g['path'])==p and g['nodes'][0]['black']==113,'corrupt parent')
    require(seal(r,f)==r,'replay')
    z=V.from_json(g)
    for w in old['ws']:f.trees[rt(a+bytes([w]))]=z[3][w]
    snap=D67/'before'
    snap.mkdir(exist_ok=True)
    for file in ('support.json.gz','support-J7.json.gz','final.json','final-J7.json','final.json.gz','verification.json','main.json.gz'):
        if not (snap/file).exists():shutil.copy2(D67/file,snap/file)
    export(f,labels)
    require(read(D67/'final-J7.json')==old,'parent changed')
    atomic(D67/'ready.json',dict(parent=r['digest'],labels=labels,base=HASH65,verified=sha((D67/'verification.json').read_bytes()).hex()))
    print('END RENEW',r['nodes'],flush=True)
def seal(c,f):
    g=c['graph'];p=bytes(g['path'])
    seal51.live=ok;seal51.book=f.rank
    with engine() as u:
        require(reachable8(p,u.r,u.pins),'invalid opening')
        t=V.from_json(g)
        return u.issue(p,t)
if __name__=='__main__':run()
