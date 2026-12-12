"""Compute paired evidence, task effort and overlap directly from the archived receipts."""
from cases52 import *
def samples(names):
    for name in names:
        for h in load52(name+'/plan.json')['tasks']:
            yield h,json.loads(gzip.decompress((Y/name/(h+'.json.gz')).read_bytes()))
def cost(names):
    counts=Counter();direct=set();seconds=0
    for h,x in samples(names):
        counts.update(tasks=1,solved=int(x['closed']),certificates=len(x['proofs']),queries=x['counts'].get('black',0))
        counts.update(x['counts'])
        seconds+=x['seconds']
        if x['closed']:direct.add(h)
    return dict(tasks=counts['tasks'],attempts=counts['attempts'],tactics=counts['tactics'],queries=counts['queries'],seconds=round(seconds,4),wall=round(sum(load52(n+'/summary.json').get('seconds',0) for n in names),3),closed=sorted(direct))
def run():
    names=['axes-deep','axes-early'];base=cost(names);new=cost(['selective']);ten=load52('ten.json')['labels']
    a=dict(samples(ten));b=dict(samples(names))
    overlap=[h for h,x in a.items() if x['closed'] and b.get(h,{}).get('closed')]
    result=dict(broad=base,selective=new,common=sorted(overlap),
        search_time=round(sum(a[h]['seconds'] for h in overlap),4),transfer_time=round(sum(b[h]['seconds'] for h in overlap),4),
        retained=sorted(set(base['closed'])&set(new['closed'])))
    return result
if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=1))
    info=json.loads((current52()/'support.json').read_bytes())
    def union(names):return set().union(*(set(info['labels'][k]) for k in names))
    standard=union(info['standard']);direct=union(info['axes']);aux=union(['recheck-'+k for k in info['patch']]);patch=union(['patch-'+k for k in info['patch']])
    print('baseline',len(standard),'direct incl descendants',len(direct),'direct delta',len(direct-standard),'recheck delta',len(aux-direct-standard),'patch delta',len(patch-aux-direct-standard))

