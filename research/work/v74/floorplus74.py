from drive74 import *
import openplus74
def choose(f,below,plans,groups,cost,i):
    # Compare all offered openings at their own 8-reply minimum. Count currently
    # unresolved exact boards only once per opening, even for transpositions.
    current={x['path']:x['b'] for x in read(DEST/'edges.json')['open'] if len(x['path'])==8}
    alternatives={p[:-1].hex()+p[-1:].hex():ts for _,p,ts,n,age in groups if len(p)==5}
    preferred={};details={}
    for row in openplus74.candidates()[0].values():
        path=row['p']
        if path not in current or not below.get(path):continue
        p=bytes.fromhex(path);ranking=[]
        for item in row['options']:
            b=item['b'];ws=item['ws'];after=item['after']
            if item['shadow'] or len(ws)!=8 or len(after)!=8 or len(set(ws))!=8:continue
            a=p+bytes([b])
            if f.rank.get(rt(a),[])[:8]!=ws:continue
            values=[]
            for w,r in zip(ws,after):
                require(rt(a+bytes([w]))==rt(bytes.fromhex(r['q'])),'wrong opening')
                values.append(r['value']['rate'])
            floor=min(values)
            require(abs(floor-item['floor'])<1e-7,'wrong minimum')
            if b==current[path]:
                if not all(k in plans for k in below[path]):continue
                ts={j:q for k in below[path] for j,q in plans[k][1].items() if j not in f.trees}
            elif a.hex() in alternatives:ts={rt(q):q for q in alternatives[a.hex()]}
            else:continue
            weight=sum(cost(q) for q in ts.values())
            ranking.append(dict(b=b,ws=ws,rates=values,floor=floor,price=round(weight,6),leaves=len(ts),old=b==current[path]))
        if ranking:
            ranking.sort(key=lambda r:(-r['floor'],r['price'],r['leaves'],not r['old'],r['b']))
            preferred[path]=ranking[0]['b'];details[path]=ranking
    atomic(D74/('floors%03d.json'%i),details)
    stats=sum(len(r)>1 and r[0]['floor']==r[1]['floor'] for r in details.values())
    print('FLOOR',len(preferred),'ties',stats,'alternate',sum(current[k]!=b for k,b in preferred.items()),flush=True)
    return preferred
