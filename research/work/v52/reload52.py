"""Resume v52 by exact receipts. A fresh in-memory replay must reproduce every edge, task and root."""
from base52 import *
def resume52():
    f=restore52();s=read(HOME52/'sealed-result.json');folder=HOME52/'result'
    require(s['release']=='result' and s['base']==BASE and sha((folder/'delta.json').read_bytes()).hex()==s['sha256'],'wrong result')
    m=read(folder/'delta.json')
    require(m['profile']==ident8() and m['previous']==BASE,'profile')
    resolved=apply(f,[str(HOME52/v) for v in m['labels']])
    require({rt(bytes.fromhex(h)) for h in m['closed']}==set(resolved),'bad merge')
    for name in m['stage']:promote(f,str(HOME52/name))
    a,b=replace_internal(f,[str(HOME52/v) for v in m['offset']]);require(not a and not m['alternatives'],'unexpected switch')
    require(cover_actual(f)==read(folder/'coverage.json'),'changed coverage')
    require(obligations(f)==read(folder/'edges.json')['open'] and report8(f)['rows']==read(folder/'pressure.json')['rows'],'edge change')
    require([q.hex() for q in f.frontier()]==read(folder/'frontier.json')['paths'],'frontier change')
    require(len(f.ready)==m['parents'] and len(f.gaps)==m['open'] and not f.bypassed and len(f.maximal)==m['roots'],'scope')
    print('RESTORED 52',len(f.ready),len(f.gaps),len(f.frontier()),len(f.maximal),flush=True)
    return f
if __name__=='__main__':resume52()

