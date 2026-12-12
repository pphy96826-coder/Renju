"""Reconstruct marginal gains after each wave without counting a partial result as a win."""
from cases56 import *
from batches53 import _read,_blob
from collections import Counter
from math import isfinite
def run():
    prev=current55();root=current56();b=root.parent
    order={p:i+1 for g in _read(prev/'next.json')['groups'] for p,i in zip(g['paths'],g['indices'])}
    demand(set(order)==set(_read(prev/'frontier.json')['paths']) and len(order)==314,'prior')
    profile=bytes.fromhex(_read(root/'delta.json')['profile'])
    joint=_read(b/'joint.json')
    def claims(tag):
        plan=_read(b/tag/'plan.json')
        counts=Counter();checked={}
        for h in plan['tasks']:
            x=_blob(b/tag/(h+'.json.gz'))
            demand(x['profile']==profile.hex() and x['closed'] and x['path']==h and len(x['proofs'])==1 and h in order and h not in checked,'claim')
            item=x['proofs'][0];g=item['graph']
            demand(h==bytes(g['path']).hex() and item['nodes']==len(g['nodes']) and
                   item['digest']==validate8(g,ranks(g),profile,35).hex(),'graph')
            checked[h]=item['digest']
            counts.update(tasks=1,solved=1,certificates=1,nodes=item['nodes'])
        s=_read(b/tag/'summary.json')
        demand(s['complete'] and +counts==Counter(s['stats']),'counts')
        return checked
    def times(tag):
        d=_read(b/tag/'summary.json');m=_read(b/tag/'plan.json')
        demand(m['workers']==12 and d['complete'] and isfinite(d['seconds']) and d['seconds']>0 and len(m['tasks'])==d['stats']['tasks'],'wave')
        return Counter(d['stats'],seconds=d['seconds'])
    t=sum((times(n) for n in joint['inputs'] if n.startswith('close-work')),Counter())
    pilot=claims('close-issued6')
    last=claims('rush-issued0')
    demand(set(pilot)<=set(last),'lost pilot')
    print('pilot',t,len(pilot),'restore',len(last)-len(pilot))
    total=Counter();base=len(last)
    for j,n in enumerate(k for k in joint['inputs'] if k.startswith('rush-work')):
        s=times(n);total+=s
        new=claims('rush-issued'+str(j+1))
        demand(last.items()<=new.items(),'nonmonotonic progression')
        h=new.keys()-last.keys()
        print(n,s['tasks'],s['solved'],round(s['seconds'],3),len(h),sum(order[p]>4 for p in h))
        last=new
    final=claims('joint-issued')
    demand(last==final and set(last)==set(_read(root/'delta.json')['closed']),'adoption')
    print('joint',total,len(final)-base)
    pair=_read(b/'paired.json'); part=claims(pair['label']); pairs=pair['rows']
    demand(pair['base']==joint['base'] and pair['profile']==profile.hex() and pair['label']=='rush-issued3','wrong paired test')
    demand([(r['half'],r['workers']) for r in pairs]==[(0,1),(0,8),(1,8),(1,1)],'paired order')
    size={p:_blob(b/pair['label']/(p+'.json.gz'))['proofs'][0]['nodes'] for p in part}
    for r in pairs:
        hand=sorted(part,key=lambda p:-size[p])[r['half']::2]
        demand(hand==r['paths'] and r['nodes']==sum(size[h] for h in hand) and
               r['digests']==[final[h] for h in hand] and isfinite(r['seconds']) and r['seconds']>0,'paired proof')
    single,parallel=[sum(r['seconds'] for r in pairs if r['workers']==i) for i in (1,8)]
    print('paired',len(part),sum(size.values()),single,parallel,single/parallel)
    for name in ('close','rush'):
        retry=[]
        for tag in joint['inputs']:
            if tag.startswith(name+'-work'):
                for h in _read(b/tag/'plan.json')['tasks']:
                    x=_blob(b/tag/(h+'.json.gz'))
                    if x['counts'].get('restarted'):retry.append((group(bytes.fromhex(h)),x['closed'],x['counts'].get('restarted'),x['counts'].get('deferred',0)))
        print('retries',name,retry)
    earlier={p for p,i in order.items() if i<=4}
    print('gains',len(final),len(earlier&final.keys()),len(final.keys()-earlier),sorted(Counter(order[h] for h in final).items()))
    def branches(folder):
        return {(r['white'],d['white']) for r in _read(folder/'pressure.json')['rows'] for d in r['white4'] if d['solved']}
    print('new white 4', sorted(branches(root)-branches(prev)))
    print('open',len(ranked_gaps(root)),sorted(Counter(v[1] for v in ranked_gaps(root).values()).items()))
if __name__=='__main__':run()

