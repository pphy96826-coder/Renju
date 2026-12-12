"""Resume v60 by exact receipts. A fresh in-memory replay must reproduce every edge, task and root."""
from seal60 import *
def resume60():
    for i in range(600):
        if (HOME60/'sealed-result.json').exists():break
        locked60();time.sleep(3)
        if 'Traceback (most recent call last)' in (HOME60/'seal60.log').read_text():raise RuntimeError('publication stopped')
    f=restore60();s=read(HOME60/'sealed-result.json');folder=HOME60/'result'
    require(s['release']=='result' and s['base']==HASH59 and sha((folder/'delta.json').read_bytes()).hex()==s['sha256'],'wrong result')
    m=read(folder/'delta.json')
    require(m['profile']==ident8() and m['previous']==HASH59,'profile')
    resolved=apply(f,[str(HOME60/v) for v in m['labels']])
    require({rt(bytes.fromhex(h)) for h in m['closed']}==set(resolved),'bad merge')
    require(not m['stage'] and not m['replaced'] and not m['switches'],'unexpected changes')
    require(not m.get('offset') and not m['alternatives'],'unexpected switch')
    require(cover_actual(f)==read(folder/'coverage.json'),'changed coverage')
    require(obligations(f)==read(folder/'edges.json')['open'] and report8(f)['rows']==read(folder/'pressure.json')['rows'],'edge change')
    require([q.hex() for q in f.frontier()]==read(folder/'frontier.json')['paths'],'frontier change')
    require(len(f.ready)==m['parents'] and len(f.gaps)==m['open'] and not f.bypassed and len(f.maximal)==m['roots'],'scope')
    print('RESTORED 60',len(f.ready),len(f.gaps),len(f.frontier()),len(f.maximal),flush=True)
    return f
if __name__=='__main__':
    resume60()
    locked60()
    if sys.argv[1:]==['activate']:
        s=read(HOME60/'sealed-result.json')
        dest=HOME60/'current.json'
        if not dest.exists():atomic(dest,s)
        require(read(dest)==s,'different existing release')
        print('CANDIDATE 60',s,flush=True)
    state=read(import47.driver.STATE)
    print('FORMAL',state['state'],state['round'],read(MAIN/'manifest.json')['width'],flush=True)










