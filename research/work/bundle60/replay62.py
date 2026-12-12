"""Rebuild the E5 work sets, count distinct unresolved leaves and trace certificates inside new proofs."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip,json,sys
from fuzzycheck60 import _stamps,_validate,key,group,demand,_blob,_read,PROFILE,BASE
D=Path(__file__).resolve().parent;R=D/'v62'
def loadall(d,n,check=False):
    f=d/n
    spec=_read(f/'plan.json');summary=_read(f/'summary.json')
    demand(summary['complete'] and spec['profile']==PROFILE.hex(),'incomplete')
    demand({p.name for p in f.glob('*.json.gz')}=={h+'.json.gz' for h in spec['tasks']},'incomplete '+str(f))
    stats=Counter();seen=set()
    for h in spec['tasks']:
        x=_blob(f/(h+'.json.gz'))
        p=bytes.fromhex(h)
        demand(x['profile']==spec['profile'] and x['path']==h and key(p) not in seen,'task mismatch')
        seen.add(key(p))
        demand(x['closed']==any(bytes(z['graph']['path'])==p for z in x['proofs']),'false closure')
        for c in x['proofs']:
            demand(bytes(c['graph']['path']).startswith(p),'bad origin')
            if check:_validate(c)
        stats.update(tasks=1,solved=int(x['closed']),certificates=len(x['proofs']),queries=x['counts'].get('black',0),nodes=sum(z['nodes'] for z in x['proofs']))
        yield p,x
    if check:demand(+stats==Counter(summary['stats']),'stats '+n)
def account(doc,final):
    used=set();sources=defaultdict(dict);by=Counter();secs=0
    def add(c,label):sources[label][c['digest']]=c['nodes']
    progress=[];seen=set()
    for i,n in enumerate(doc['inputs']):
        state=_read(R/f'progress-{i}.json')
        demand(state['inputs']==doc['inputs'][:i+1] and state['base']==doc['base'] and state['summary']==doc['summary'][:i+1],'wave')
        now=set(p for p,_ in loadall(R,f'round-{i}'))
        demand(seen<=now and not set(bytes.fromhex(h) for h in state['todo'])&now and len(now)+len(state['todo'])==122,'wrong closure')
        progress.append(len(now));seen=now
        for p,x in loadall(R,n,True):
            demand(key(p) not in used,'scheduled twice')
            used.add(key(p))
            by.update(tasks=1,solved=int(x['closed']),certs=len(x['proofs']),queries=x['counts'].get('black',0))
            for c in x['proofs']:add(c,'current')
        s=_read(R/n/'summary.json')
        demand(dict(s['stats'],seconds=s['seconds'])==doc['summary'][i],'counts')
        secs+=s['seconds']
    print('WORK',dict(by),'seconds',round(secs,3),'roots',progress)
    for n in ['trial-0','trial-3','trial-1','trial-2']+[f'patch-work{i}' for i in range(8)]+[f'sibling-{i}' for i in range(3)]:
        for p,x in loadall(D/'bench60',n):
            for c in x['proofs']:add(c,'borrow' if n in ['trial-0','trial-3'] else 'past')
    for n in ['direct-61','exchange-61']:
        for p,x in loadall(D/'v61',n):
            for c in x['proofs']:add(c,'previous')
    same=Counter()
    ranks={h:i+1 for z in _read(D/'v61/result/next.json')['groups'] for h,i in zip(z['paths'],z['indices'])}
    choices={v['p']:v for v in _read(D/'v61/priorities.json')['rows']}
    actual={}
    for p,x in loadall(R,final):
        c,=x['proofs'];g=c['graph'];stamps=_stamps(c)
        z=g['nodes'][0];b=z['vcf'][0] if 'vcf' in z else z['black']
        hits={n:len(stamps['branches']&sources[n].keys()) for n in ('current','borrow','past','previous')}
        same.update(hits)
        eq=[j for j,v,m in choices.get(p.hex(),{}).get('src',[]) if m==b]
        print('ADOPTED',group(p),ranks[p.hex()],group([b]),c['nodes'],hits,'same move',eq)
        actual[p]=c
    demand(set(actual)==seen,'incomplete issuance')
    print('ROOT MATCHES',dict(same),'E5',[(group(bytes.fromhex(h)[-5:]),group(v['miss'])) for h,v in state['pair'].items() if 'miss' in v])
def fair():
    v=_read(R/'progress-5.json')
    rows=[r['pending'] for h,r in v['pair'].items() if bytes.fromhex(h)[9]==128 and r.get('pending')]
    freq=Counter(key(bytes.fromhex(p)) for row in rows for p in row)
    tasks=list(loadall(R,'fair-0',True))
    demand(len(rows)==3 and sum(freq.values())==38 and len(freq)==len(tasks)==30 and {key(p) for p,x in tasks}==freq.keys(),'I7 overlap')
    print('I7',sum(freq.values()),'references',len(freq),'unique',sum(x['closed'] for p,x in tasks),'solved',sum(freq[key(p)] for p,x in tasks if x['closed']),'uses')
    for n in range(3):
        path=R/f'fair-{n}.json'
        if not path.is_file():break
        check=_read(path)
        if n:list(loadall(R,f'fair-{n}',True))
        for h,c in check['issued'].items():
            demand(bytes(c['graph']['path']).hex()==h,'wrong position');_validate(c)
        print(path.name,len(check['issued']),'closed',[(group(bytes.fromhex(h)[-5:]),group(v['miss'])) for h,v in check['pair'].items() if 'miss' in v])
if __name__=='__main__':
    if len(sys.argv)>1:
        i=int(sys.argv[1]);account(_read(R/f'progress-{i}.json'),f'round-{i}')
    else:account(_read(R/'joint.json'),'joint-issued')
    if (R/'fair-0.json').exists():fair()
