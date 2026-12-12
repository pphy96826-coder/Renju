"""Resume v64 by exact receipts. A fresh in-memory replay must reproduce every edge, task and root."""
from seal64 import *
def resume64():
    for i in range(600):
        if (HOME64/'sealed-result.json').exists():break
        locked64();time.sleep(3)
        if 'Traceback (most recent call last)' in (HOME64/'seal64.log').read_text():raise RuntimeError('publication stopped')
    f=restore64();s=read(HOME64/'sealed-result.json');folder=HOME64/'result'
    require(s['release']=='result' and s['base']==HASH63 and sha((folder/'delta.json').read_bytes()).hex()==s['sha256'],'wrong result')
    m=read(folder/'delta.json')
    require(m['profile']==ident8() and m['previous']==HASH63,'profile')
    plan=install64(f)
    require(plan['stats']['direct']==m['closed'] and plan['stats']['superseded']==m['replaced'] and plan['stats']['bypassed']==m['discarded'],'changed frontier')
    require(m['switches']=={j['p']:j['claim']['graph']['nodes'][0]['black'] for j in plan['attached'] if j['kind']=='replace'},'changed switches')
    require(not m['stage'] and not m.get('offset') and not m['alternatives'],'unexpected switch')
    require(cover_actual(f)==read(folder/'coverage.json'),'changed coverage')
    require(obligations(f)==read(folder/'edges.json')['open'] and report8(f)['rows']==read(folder/'pressure.json')['rows'],'edge change')
    require([q.hex() for q in f.frontier()]==read(folder/'frontier.json')['paths'],'frontier change')
    require(len(f.ready)==m['parents'] and len(f.gaps)==m['open'] and len(f.bypassed)==m["bypassed"] and len(f.maximal)==m['roots'],'scope')
    print('RESTORED 64',len(f.ready),len(f.gaps),len(f.frontier()),len(f.maximal),flush=True)
    return f
if __name__=='__main__':
    resume64()
    locked64()
    if sys.argv[1:]==['activate']:
        s=read(HOME64/'sealed-result.json')
        dest=HOME64/'current.json'
        if not dest.exists():atomic(dest,s)
        require(read(dest)==s,'different existing release')
        print('CANDIDATE 64',s,flush=True)
    state=read(import47.driver.STATE)
    print('FORMAL',state['state'],state['round'],read(MAIN/'manifest.json')['width'],flush=True)














