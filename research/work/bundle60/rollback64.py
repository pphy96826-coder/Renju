"""Replay counterfactual policies. Count proof receipts separately from open-sibling cost estimates."""
import hashlib,gzip,json,statistics
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parent/'v64'
def read(name):return json.loads((D/name).read_bytes())
def run():
    data=read('layout.json');pool=read('pool.json')
    assert pool['base']==read('../v63/current.json')['sha256']
    idx={(r['p'],r['b']):r for r in pool['trials']}
    records={};sha=lambda x:hashlib.sha256(x).hexdigest()
    for f in (D/'attempts').glob('*.gz'):
        r=json.loads(gzip.decompress(f.read_bytes()))
        i=r['ind'];h=bytes.fromhex(r['line'])
        assert f.name==sha(h+bytes([i]))+'.json.gz' and i%2==0
        assert r['local']==bool(r['claim']) and r['complete']==bool(r['local'] and r['top']<=r['common'])
        p=idx[h[:i].hex(),h[i]]
        assert all(x['b']!=h[i] and x['ws']==next(z['ws'] for z in p['options'] if z['move']==x['b']) and x['closed']==(not x['missing']) for x in r['trials'])
        if r['claim']:
            g=r['claim']['graph']
            assert g['path']==list(h[:r['top']]) and len(g['nodes'])==r['claim']['nodes']
            print('Proof',r['line'][:16],i+1,r['trials'][-1]['b'],r['top']+1,r['common']+1,r['claim']['nodes'])
        records[r['line'],i]=r
    assert len(records)==sum(len(set(sum(r['choices'].values(),[]))) for r in data)
    print('Groups, unique probes, repairs',len(data),len(idx),len(records))
    for budget in (1,3):
        for policy in ('near','middle','early','adaptive'):
            c=Counter();cost=[]
            for n,case in enumerate(data):
                trials=[]
                for i in case['choices'][policy][:budget]:
                    r=records[case['line'],i];trials.append(r)
                    if r['complete']:break
                residual=min(t['residual'] for t in trials)
                cost.append(residual)
                c.update(groups=1,calls=len(trials),available=any(t['trials'] for t in trials),local=any(t['local'] for t in trials),
                    full=any(t['complete'] for t in trials),residual=residual,seconds=sum(t['elapsed']+t['probes'] for t in trials))
            c['seconds']=round(c['seconds'],2)
            print(budget,policy,dict(c),'median',statistics.median(cost))
    active=read('complete.json')['rows']
    for name,rows in [('active',[e for e in active if e['category']=='active']),('known',[e for e in active if e['category']=='known']),('prior',read('../v63/review.json')['rows'])]:
        c=Counter()
        for e in rows:
            y=e['after'];x=e['before']
            if not y or y['rate']==None:c['unknown']+=1;continue
            low=y['rate']<.50
            flat=y['rate']==.50
            c.update(valid=1,low=low,flat=flat,alert=e['alert'],confirmed=e.get('confirmed',False),low_only=low and not e['alert'],union=low or e.get('confirmed',False))
            if low and e.get('post2'):c['low_retest']+=int(e['post2']['rate']<.50)
            if name!='prior' and low:assert e['event'] and e['event']['low']
        print(name,len(rows),dict(c))
if __name__=='__main__':run()
