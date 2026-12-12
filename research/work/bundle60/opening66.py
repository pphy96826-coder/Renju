"""Offline consistency audit of v66 opening evaluations. No engine or referee is run."""
import argparse,hashlib,json,math,re
from pathlib import Path


HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/'v65/result').is_dir() else HERE.parent/'bundle60'
BASE='ddfa6e8193ec4eff7acd5d8ea0fe5e464ea7d02af9d706805da437c6e6637e28'
PROFILE='7c560c3fa315acc30e0acdc222796355a3c9ccfe13df10d880b9bcae8f208bfb'
def read(path):return json.loads(path.read_bytes())
def require(ok,why):
    if not ok:raise ValueError(why)
def key(p):return p[:2]+bytes(sorted(p[::2]))+b'\xff'+bytes(sorted(p[1::2]))
def point(v):return chr(65+v%15)+str(15-v//15)
def near(v,p):
    for u in p:
        x,y=sorted((abs(u%15-v%15),abs(u//15-v//15)))
        if y<=3 or y==4 and x in (0,4):return True
    return False

def score(z,q,ms):
    require(z and z['ms']==ms and z['move'] not in q and 0<=z['move']<225 and
            near(z['move'],q) and z['pv'][:1]==[z['move']] and
            math.isfinite(z['seconds']) and z['seconds']>=0,'score identity '+q.hex())
    v=str(z['eval'])
    if re.fullmatch(r'[+-]M(?:\d+|\*)',v):rate=float(v[0]=='+')
    elif re.fullmatch(r'[+-]?\d+',v):rate=1/(1+math.exp(-int(v)/200))
    else:raise ValueError('unscored reply '+q.hex())
    length=(int(v[2:]) if v.startswith('+M') and v[2:].isdigit() else 999 if v.startswith('-M')
            else 200-int(v)/10000 if v.lstrip('-').isdigit() else 200)
    require(type(z['rate']) in (int,float) and abs(rate-z['rate'])<1e-14,'wrong Black rate '+q.hex())
    return rate,length

def cases(root):
    folder=root/'v65';prior=folder/'result'
    snap=read(folder/'current.json')
    require(snap==read(folder/'sealed-result.json') and snap['release']=='result' and
            snap['sha256']==hashlib.sha256((prior/'delta.json').read_bytes()).hexdigest()==BASE,
            'unrecognized v65')
    starts=[];others=[];edges=read(prior/'edges.json')['open']
    for row in read(prior/'pressure.json')['rows']:
        if row['verified']:continue
        for z in edges:
            h=z['path']
            if len(h)>8 or not h.startswith(row['h']):continue
            n=row['pending'] if len(h)==4 else next(x['pending'] for x in row['white4']
                                                     if x['white']==point(int(h[-2:],16)))
            (starts if len(h)==4 else others).append(dict(p=h,old=z['b'],need=z['need'],order=z['order'],pending=n))
    return starts+sorted(others,key=lambda r:(-r['pending'],r['p']))

def phase(file,source,ms,archive=None):
    data=read(file);rows=data['rows']
    require(data['base']==BASE and data['profile']==PROFILE and data['ms']==ms and
            len(rows)==len(source),'incomplete phase '+file.name)
    first={};seen={};count=0
    for old,row in zip(source,rows):
        p=bytes.fromhex(old['p']);inc=old['old']
        require(all(row[k]==old[k] for k in ('p','old','need','order','pending','pinned')),'scope drift')
        picks=old['options']
        if ms==2100:
            selected={x['b'] for x in picks[:2]}|{inc,old['best']}
            picks=[x for x in picks if x['b'] in selected]
        expected={o['b']:o for o in picks}
        require(len(expected)==len(picks)==len(row['options']) and inc in expected,'candidate coverage')
        for o in picks:
            for w in o['ws']:
                q=p+bytes([o['b'],w]);first.setdefault(key(q),q.hex())
        ranked=[]
        for o in row['options']:
            count+=1;b=o['b'];r=expected.pop(b,None)
            require(r and all(r[k]==o[k] for k in ('ws','probe','shadow')) and len(o['after'])==8,
                    'changed candidate or replies '+old['p'])
            values=[]
            for w,entry in zip(o['ws'],o['after']):
                q=p+bytes([b,w]);k=key(q)
                require(entry['q']==first[k] and seen.setdefault(k,entry)==entry,'unmatched transposition '+q.hex())
                values.append(score(entry['value'],q,ms))
            rates,lengths=zip(*values)
            metrics=(sum(rates)/8,min(rates),sum(lengths)/8)
            require(all(abs(o[n]-v)<1e-12 for n,v in zip(('mean','floor','length'),metrics)),
                    'aggregate mismatch '+old['p'])
            ranked.append((-metrics[0],-metrics[1],metrics[2],b))
        require(ranked==sorted(ranked),'incorrect mean/floor/length tie break')
        best=next(o for o in row['options'] if not o['shadow'])
        base=next(o for o in row['options'] if o['b']==inc)
        require(row['best']==best['b'] and abs(row['gain']-(best['mean']-base['mean']))<1e-12,
                'ineligible winner or incorrect gain')
    require(data['unique']==len(first)==len(seen),'unique board count')
    if archive is not None:
        # The timed searches are independent. A board may be scored again
        # in another batch, so report the difference without pooling it.
        scores={k:v['value']['rate'] for k,v in seen.items()}
        prior=archive.setdefault(ms,{})
        cross=[abs(scores[k]-prior[k]) for k in scores.keys()&prior.keys()]
        if cross:
            print(ms,'shared across batches',len(cross),'different',sum(x>0 for x in cross),
                  'max absolute score shift',round(max(cross),6))
        prior.update(scores)
    print(file.name,'positions',len(rows),'options',count,'scores',count*8,'unique',len(seen),
          'changes',sum(r['best']!=r['old'] for r in rows))
    return rows


def check(root=ROOT,details=False):
    folder=root/'v66';lst=cases(root);pins=read(folder/'pins.json')
    require(lst==read(folder/'list.json') and set(pins)=={r['p'] for r in lst},'opening list mismatch')
    results=[];archive={}
    for prefix,source in [('',lst[:17]),('remaining-',lst[17:])]:
        f=lambda label: folder/(prefix+label+'.json')
        if prefix and not any(f(n).exists() for n in ('initial','final')):continue
        choices=read(f('choices'))
        require(len(choices)==len(source),'incomplete choices')
        for original,r in zip(source,choices):
            pin=pins[r['p']];p=bytes.fromhex(r['p']);opts=r['options']
            require(all(r[k]==v for k,v in original.items()) and pin in (None,r['old']) and
                    r['pinned'] is (pin is not None) and 1<=len(opts)<=4 and
                    opts[0]['b']==r['old'] and opts[0]['ws']==r['order'],'original or pin changed')
            for o in opts:
                b=o['b'];a=p+bytes([b]);ws=o['ws'];z=o['probe']
                require(o['shadow'] is (pin is not None and b!=pin) and len(ws)==8 and
                        len(set(a)|set(ws))==len(a)+8 and near(b,p) and
                        all(type(w) is int and 0<=w<225 and near(w,a) for w in ws),'illegal option geometry')
                if z:
                    require(z['move']==b and z['ms'] in (2300,2800),'incorrect probe')
                    score(z,p,z['ms'])
        initial=phase(f('initial'),choices,800,archive)
        final=phase(f('final'),initial,2100,archive)
        for a,r in zip(initial,final):
            opts={x['b']:x for x in r['options']}
            old=opts[r['old']];new=opts[r['best']];raw=r['options'][0]
            results.append(dict(path=' '.join(map(point,bytes.fromhex(r['p']))),pin=r['pinned'],
                old=point(old['b']),initial=point(a['best']),best=point(new['b']),unrestricted=point(raw['b']),
                gain=r['gain'],floor_gain=new['floor']-old['floor'],shadow_gain=raw['mean']-new['mean'],
                prior_mean=old['mean'],prior_floor=old['floor'],best_mean=new['mean'],best_floor=new['floor']))
    changes=[x for x in results if x['old']!=x['best']]
    print('checked',len(results),'of',len(lst),'pinned',sum(x['pin'] for x in results),
          'changed',len(changes),'stable switches',sum(x['initial']==x['best'] for x in changes),
          'floor improved',sum(x['floor_gain']>0 for x in changes),
          'floor reduced',sum(x['floor_gain']<0 for x in changes))
    for row in results:
        if row['pin']:
            print('pinned',row['path'],'kept',row['best'],'unrestricted',row['unrestricted'],
                  'shadow difference',round(row['shadow_gain'],6))
    if details:print(json.dumps(results,indent=2))
    return results

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path,default=ROOT)
    parser.add_argument('--details',action='store_true')
    args=parser.parse_args()
    check(args.bundle,args.details)
