"""Check paired tasks and recalculate timings, proofs and overlaps from the experiment receipts."""
from batches53 import _read, _blob, _siblings
from cases53 import D, current53, ranks, demand, validate8
from collections import Counter
import random
base = D/'v53'
def run():
    root = current53()
    initial = _read(base/'quick'/'plan.json')
    profile = bytes.fromhex(initial['profile'])
    sample = list(initial['tasks'])
    demand(len(set(sample))==len(sample)==96,'selection')
    random.Random(53).shuffle(sample)
    runs = {'guided':{},'plain':{}}
    time = Counter()
    for j, mode in enumerate(('plain','guided','guided','plain')):
        folder = base/('bench-%d-'%j+mode)
        plan = _read(folder/'plan.json')
        summary = _read(folder/'summary.json')
        demand(plan['tasks']==sample[j//2::2] and plan['profile']==profile.hex() and
               (plan['secs'],plan['ms'],plan['workers'])==(7,450,12) and summary['complete'],'schedule')
        counts = Counter()
        for h in plan['tasks']:
            x = _blob(folder/(h+'.json.gz'))
            demand(x['path']==h and x['profile']==plan['profile'] and h not in runs[mode] and
                   type(x['closed']) is bool and x['seconds'] >= 0, 'branch identity')
            if mode=='guided':
                _siblings(x,bytes.fromhex(h))
            if x['closed']:
                demand(len(x['proofs'])==1 and bytes(x['proofs'][0]['graph']['path']).hex()==h,'wrong root')
            counts.update(tasks=1,solved=int(x['closed']),certificates=len(x['proofs']),
                          queries=x['counts'].get('black',0))
            for cert in x['proofs']:
                g = cert['graph']
                demand(bytes(g['path']).hex().startswith(h) and cert['nodes']==len(g['nodes']) and
                       validate8(g,ranks(g),profile,35).hex()==cert['digest'], 'invalid trial receipt')
                counts['nodes']+=cert['nodes']
            runs[mode][h]=x
        demand(+counts==Counter(summary['stats']),'bad experiment summary')
        time[mode] += summary['seconds']
        print(j,mode,counts['tasks'],counts['solved'],counts['queries'],round(summary['seconds'],4))
    a,b = (set(h for h,x in runs[k].items() if x['closed']) for k in ('plain','guided'))
    both = a&b
    for mode in ('plain','guided'):
        cases = runs[mode]
        print(mode,'solved',sum(x['closed'] for x in cases.values()),'wall',round(time[mode],4),
              'task seconds',round(sum(x['seconds'] for x in cases.values()),4),
              'queries',sum(x['counts'].get('black',0) for x in cases.values()),
              'common seconds',round(sum(cases[h]['seconds'] for h in both),4))
    print('both',len(both),'union',len(a|b),'pending in v53',len((a|b)&set(_read(root/'frontier.json')['paths'])))
    labels = _read(root/'support.json')['labels']
    for k,items in labels.items():
        if items:print(k,len(items),'exclusive',len(set(items)-set().union(*(set(v) for n,v in labels.items() if n!=k))))
if __name__=='__main__':run()

