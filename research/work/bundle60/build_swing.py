"""Pack the real Rapfi black-turn measurements. Never promote estimates to proofs."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from collections import Counter

HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError(reason)
def rate(e):
    if e is None:return None
    s=str(e)
    if re.fullmatch(r'[+-]M(?:[0-9]+|\*)?',s):return float(s[0]=='+')
    if not re.fullmatch(r'[+-]?[0-9]+',s):return None
    x=int(s)/200
    return 1/(1+math.exp(-x)) if x>=0 else math.exp(x)/(1+math.exp(x))
def pos(q):return tuple(tuple(sorted(q[n::2])) for n in (0,1))
def compare(x,y):
    if not x or not y or x['rate'] is None or y['rate'] is None:return None
    return round(x['rate']-y['rate'],8)
def check_move(x,p,ms):
    if x is None:return
    b=x['move']
    require(type(b) is int and 0<=b<225 and b not in p and x['ms']==ms and x['seconds']>=0,'invalid move or budget')
    actual=rate(x['eval'])
    require((actual==x['rate']) or (actual is not None and x['rate'] is not None and math.isclose(actual,x['rate'],rel_tol=1e-12)),'wrong black win estimate')
def pack(s,bundle,partial=False):
    plan=s/'review-plan.json'
    spec=read(plan)
    require(spec['delta']==.2 and spec['scale']==200 and spec['model']=='2fa08cb15cf240d9533548c3e011b03d46809f6858362e97ee873d0632aa2015','changed experiment')
    hashes={'review-plan.json':sha(plan)}
    source=s/'review.json'
    if source.exists():
        data=read(source)
        require(data['base']==spec['base'] and data['profile']==spec['profile'] and len(data['rows'])==len(spec['rows']),'incomplete or stale snapshot')
        rows=data['rows'];hashes['review.json']=sha(source)
    elif partial:
        rows=[]
        for k in spec['rows']:
            f=s/'reviews'/(k['p']+'.json')
            if f.exists():rows.append(read(f));hashes[str(f.relative_to(s))]=sha(f)
    else:raise FileNotFoundError(source)
    checked={};pressure=Counter();todo={}
    if bundle:
        d=bundle/'v62'
        snap=read(d/'current.json')
        release=d/snap['release']
        require(snap==read(d/'sealed-result.json') and snap['sha256']==sha(release/'delta.json')==spec['base']
                and read(release/'delta.json')['profile']==spec['profile'],'v62 linkage')
        todo=read(d/'joint.json')['todo']
        for root,tails in todo.items():
            for h in tails:
                if not h.startswith(root):continue
                t=bytes.fromhex(h)
                for i in range(len(root)//2,min(len(t),29),2):
                    pressure[pos(t[:i]),t[i],t[i+1]]+=1
    require(bool(rows),'no measurements')
    expected={r['p']:r for r in spec['rows']}
    require(len(expected)==len(spec['rows']),'duplicate plan')
    for row in rows:
        h=row['p']
        require(h in expected and h not in checked and all(row[k]==v for k,v in expected[h].items()),'unexpected input')
        p=bytes.fromhex(h);q=p+bytes([row['b'],row['w']])
        require(h.startswith(row['root']) and len(p)%2==0 and max(q)<225 and len(q)==len(set(q)) and 1<=row['rank']<=8,'bad position')
        if todo:
            require(any(t.startswith(q.hex()) for t in todo[row['root']]),'outside search plan')
            require(pressure[pos(p),row['b'],row['w']]==row['pressure'],'different plan count')
        check_move(row['before'],p,850);check_move(row['after'],q,850)
        d=compare(row['before'],row['after'])
        alert=d is not None and d>=spec['delta']
        require(d==row['delta'] and alert==row['alert'],'bad drop or initial alert')
        second=False
        if alert:
            check_move(row['pre2'],p,2100);check_move(row['post2'],q,2100)
            d2=compare(row['pre2'],row['post2'])
            second=d2 is not None and d2>=spec['delta']
            require(d2==row['delta2'],'wrong second reading')
        options=row['alternatives']
        require(row['confirmed']==second and (not options or (second and row.get('reason')=='excluded')),'improper backtrack')
        require(len(set(x['move'] for x in options))==len(options)<=3,'repeated suggestion')
        for x in options:
            check_move(x,p,2400)
            require(x['move']!=row['b'] and x['state'] in ('tested','counter','terminal','unsuitable'),'old move or wrong disposition')
            if x['state'] in ('tested','counter'):
                ws=x['ws'];a=p+bytes([x['move']])
                require(len(set(ws))==len(ws)==8 and not set(ws)&set(a) and min(ws)>=0 and max(ws)<225
                        and set(x['miss'])<=set(ws),'invalid white response list')
        checked[h]=row
    rank_file=s/'review-ranks.json'
    if rank_file.exists() and source.exists():
        frozen=read(rank_file)
        keys=set()
        for r in rows:
            p=bytes.fromhex(r['p'])
            a=(p+bytes([r['b']])).hex()
            require(len(frozen[a])==len(set(frozen[a]))==8 and frozen[a][r['rank']-1]==r['w'],'wrong ranked response')
            keys.add(a)
            for x in r['alternatives']:
                if 'ws' not in x:continue
                fork=(p+bytes([x['move']])).hex()
                require(frozen[fork]==x['ws'],'changed alternative order')
                keys.add(fork)
        require(keys==set(frozen),'unexpected frozen rankings')
    route_file=s/'rerouted.json' 
    if route_file.exists() and source.exists():
        history=read(route_file)
        require(history['base']==spec['base'],'wrong replan origin')
        hashes['rerouted.json']=sha(route_file)
        rerouted=set()
        for event in history['rows']:
            if not event['risk']:continue
            h=event['p'];r=checked[h];p=bytes.fromhex(h)
            require(h not in rerouted and r['confirmed'] and event['old']==r['b'],'different review')
            rerouted.add(h)
            moves={x['move']:x for x in r['alternatives']}
            for z in event['alternatives']:
                x=moves[z['move']]
                require(x.get('ws')==z['ws'] and set(z['miss'])<=set(z['ws']),'wrong rechecked order')
            new=event.get('new')
            require(new is None or (type(new) is int and 0<=new<225 and new not in p),'invalid plan selection')
            if event.get('retired'):require(new!=r['b'],'retired move remains')
            r['route']=dict(new=new,retired=event.get('retired',False),leaves=event['leaves'],
                            accepted=[z['move'] for z in event['alternatives']])
        require(rerouted=={r['p'] for r in rows if r['confirmed']},'incomplete replan')
    return dict(base=spec['base'],profile=spec['profile'],model=spec['model'],engine=spec['engine'],
                count=len(expected),rows=rows,threshold=spec['delta'],hashes=hashes,final=source.exists())
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('data',nargs='?',type=Path,default=HERE if (HERE/'review-plan.json').exists() else HERE.parent/'swing63')
    parser.add_argument('--bundle',type=Path,default=HERE.parent if (HERE.parent/'v62'/'current.json').exists() else HERE.parent/'bundle60')
    parser.add_argument('--partial',action='store_true',help='use only currently available review files')
    args=parser.parse_args()
    db=pack(args.data.resolve(),args.bundle.resolve(),args.partial)
    text=json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    print(len(db['rows']),'/',db['count'],'alert',sum(r['alert'] for r in db['rows']),'confirmed',sum(r['confirmed'] for r in db['rows']),'unknown',sum(r['delta'] is None for r in db['rows']),'options',Counter(x['state'] for r in db['rows'] for x in r['alternatives']))
    (HERE/'Swing-v63.html').write_text((HERE/'swing.html.in').read_text().replace('__PAYLOAD__',text))
