"""Aggregate actual costs, compare first choices at identical starting boards, and distinguish score swings from promotions."""
from pathlib import Path
from collections import Counter
import statistics,gzip,math,json
from monitor63 import value as rate
R=Path(__file__).resolve().parent/'v63'
def read(path):return json.loads((R/path).read_bytes())
def check(row,limit):
    if not row:return
    assert row['ms']==limit and row['seconds']>=0 and abs(rate(row['eval'])-row['rate'])<1e-12
def compare():
    base=read('review-plan.json')
    paired=read('paired.json')
    assert paired['base']==base['base'] and paired['profile']==base['profile']
    rows=paired['rows']
    assert [x['p'] for x in rows]==[x['p'] for x in base['rows']]
    c=Counter();diff=[];old=[];new=[]
    for r in rows:
        p=bytes.fromhex(r['p']);ms=r['short']
        assert ms==(148 if len(p)<=12 else 112)
        x,y=r['rows'][str(ms)],r['rows']['1200']
        check(x,ms);check(y,1200)
        if not x or not y:
            c['unrated']+=1;continue
        old.append(x);new.append(y)
        assert set(r['tests'])=={str(z['move']) for z in (x,y)}
        a,b=(r['tests'][str(z['move'])] for z in (x,y))
        for z in (a,b):
            if z['state']=='ranked':
                assert len(set(z['ws']))==len(z['ws'])==8 and not set(z['ws'])&set(p) and set(z['miss'])<=set(z['ws'])
                check(z.get('reply'),900)
        if x['move']==y['move']:
            c['same']+=1;continue
        c['changed']+=1
        if not all(z.get('reply') and z['reply']['rate']!=None for z in (a,b)):
            c['different_unrated']+=1;continue
        gap=b['reply']['rate']-a['reply']['rate']
        diff.append(gap)
        c['higher' if gap>0 else 'lower' if gap<0 else 'equal']+=1
        c['fewer' if len(b['miss'])<len(a['miss']) else 'more' if len(b['miss'])>len(a['miss']) else 'same_missing']+=1
        c['short_misses']+=len(a['miss']);c['long_misses']+=len(b['miss'])
    print('Matched',len(rows),dict(c),'mean_delta_changed',statistics.mean(diff) if diff else None)
    for group in [old,new]:
        print('Mean milliseconds and depth',len(group),round(statistics.mean(z['seconds'] for z in group)*1000,2),round(statistics.mean(z['depth'] for z in group if z['depth'] is not None),2))
def verify(e):
    p=bytes.fromhex(e['p']);b=e['b'];w=e['w']
    assert len(p)%2==0 and b not in p and w not in p and w!=b
    for start,end,d in [('before','after','delta'),('pre2','post2','delta2')]:
        x,y=e[start],e[end]
        assert e[d]==round(rate(x['eval'])-rate(y['eval']),8)
        if start=='pre2':check(x,2100);check(y,2100)
    assert e['delta']>=.2 and e['confirmed']==(e['delta2']>=.2)
    if not e['confirmed']:assert not e['alternatives']
    for r in e['alternatives']:
        check(r,2400)
        assert r['move']!=b and r['move'] not in p
        if r['valid']:assert len(set(r['ws']))==len(r['ws']) in (0,8)
def run():
    compare()
    for e in read('stress.json')['events']:
        verify(e);assert e['confirmed'] and any(o['valid'] for o in e['alternatives'])
    decision=read('joint.json');progress=read('active.json')['progress'];totals=Counter();counts=Counter()
    assert len(progress)==len(decision['inputs'])==len(decision['summary'])
    alerts=confirmed=0
    for name,pr,stats in zip(decision['inputs'],progress,decision['summary']):
        folder=R/name;current=Counter()
        for task in read(folder/'plan.json')['tasks']:
            r=json.load(gzip.open(folder/(task+'.json.gz')))
            assert task==r['path'] and r['profile']==decision['profile']
            current.update(r['counts'])
            for e in r['risk']:
                verify(e);alerts+=1;confirmed+=int(e['confirmed'])
        assert pr['label']==name and current==pr['counts']
        totals.update(stats);counts.update(current)
        print(name,pr['claims'],pr['leaves'],stats['solved'],round(stats['seconds'],2))
    print('Main batches',dict(totals))
    print('Measured roots',counts['deep_root'],'mean ms',round(counts['root_ms']/counts['deep_root'],1),'mean depth',round(counts['root_depth']/counts['deep_root'],2))
    print('Online pairs, alerts, confirmed, changed',counts['pairs'],alerts,confirmed,counts['rollback'])
if __name__=='__main__':run()
