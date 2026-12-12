"""Resume v55 by exact receipts. A fresh in-memory replay must reproduce every edge, task and root."""
from seal55 import *
def resume55():
    f=restore55()
    for i in range(150):
        if (HOME55/'sealed-result.json').exists():break
        guard55();time.sleep(3)
    selectdb(f,'union');s=read(HOME55/'sealed-result.json');folder=HOME55/'result'
    require(s['release']=='result' and s['base']==HASH54 and sha((folder/'delta.json').read_bytes()).hex()==s['sha256'],'wrong result')
    m=read(folder/'delta.json')
    require(m['profile']==ident8() and m['previous']==HASH54,'profile')
    resolved=apply(f,[str(HOME55/v) for v in m['labels']])
    require({rt(bytes.fromhex(h)) for h in m['closed']}==set(resolved),'bad merge')
    require(not m['stage'] and not m['replaced'] and not m['switches'],'unexpected changes')
    require(not m.get('offset') and not m['alternatives'],'unexpected switch')
    require(cover_actual(f)==read(folder/'coverage.json'),'changed coverage')
    require(obligations(f)==read(folder/'edges.json')['open'] and report8(f)['rows']==read(folder/'pressure.json')['rows'],'edge change')
    require([q.hex() for q in f.frontier()]==read(folder/'frontier.json')['paths'],'frontier change')
    require(len(f.ready)==m['parents'] and len(f.gaps)==m['open'] and not f.bypassed and len(f.maximal)==m['roots'],'scope')
    print('RESTORED 55',len(f.ready),len(f.gaps),len(f.frontier()),len(f.maximal),flush=True)
    return f
if __name__=='__main__':
    resume55()
    guard55()
    if sys.argv[1:]==['activate']:
        s=read(HOME55/'sealed-result.json')
        dest=HOME55/'current.json'
        if not dest.exists():atomic(dest,s)
        require(read(dest)==s,'different existing release')
        print('CANDIDATE 55',s,flush=True)
    state=read(import47.driver.STATE)
    print('FORMAL',state['state'],state['round'],read(MAIN/'manifest.json')['width'],flush=True)




