"""Resume v65 by exact receipts. A fresh in-memory replay must reproduce every edge, task and root."""
from seal65 import *
def resume65():
    for i in range(600):
        if (HOME65/'sealed-result.json').exists():break
        guard65();time.sleep(3)
        if 'Traceback (most recent call last)' in (HOME65/'seal65.log').read_text():raise RuntimeError('publication stopped')
    f=restore65();s=read(HOME65/'sealed-result.json');folder=HOME65/'result'
    require(s['release']=='result' and s['base']==HASH64 and sha((folder/'delta.json').read_bytes()).hex()==s['sha256'],'wrong result')
    m=read(folder/'delta.json')
    require(m['profile']==ident8() and m['previous']==HASH64,'profile')
    resolved=apply(f,[str(HOME65/v) for v in m['labels']])
    require({rt(bytes.fromhex(h)) for h in m['closed']}==set(resolved),'bad merge')
    require(not m['stage'] and not m['replaced'] and not m['switches'],'unexpected changes')
    require(not m.get('offset') and not m['alternatives'],'unexpected switch')
    require(cover_actual(f)==read(folder/'coverage.json'),'changed coverage')
    require(obligations(f)==read(folder/'edges.json')['open'] and report8(f)['rows']==read(folder/'pressure.json')['rows'],'edge change')
    require([q.hex() for q in f.frontier()]==read(folder/'frontier.json')['paths'],'frontier change')
    require(len(f.ready)==m['parents'] and len(f.gaps)==m['open'] and sorted(f.paths[k].hex() for k in f.bypassed)==m["discarded"] and len(f.maximal)==m['roots'],'scope')
    print('RESTORED 65',len(f.ready),len(f.gaps),len(f.frontier()),len(f.maximal),flush=True)
    return f
if __name__=='__main__':
    resume65()
    guard65()
    if sys.argv[1:]==['activate']:
        s=read(HOME65/'sealed-result.json')
        dest=HOME65/'current.json'
        if not dest.exists():atomic(dest,s)
        require(read(dest)==s,'different existing release')
        print('CANDIDATE 65',s,flush=True)
    state=read(import47.driver.STATE)
    print('FORMAL',state['state'],state['round'],read(MAIN/'manifest.json')['width'],flush=True)














