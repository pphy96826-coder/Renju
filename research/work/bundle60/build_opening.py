"""Check the v66 opening study against v65 and pack a self-contained browser page."""
import argparse, hashlib, json, math, re
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE='ddfa6e8193ec4eff7acd5d8ea0fe5e464ea7d02af9d706805da437c6e6637e28'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def co(x):return chr(65+x%15)+str(15-x//15)
def position(q):return q[:2],tuple(sorted(q[::2])),tuple(sorted(q[1::2]))
def rate(v):
    v=str(v)
    if re.fullmatch(r'[+-]M(?:[0-9]+|\*)',v):return float(v[0]=='+')
    require(re.fullmatch(r'[+-]?[0-9]+',v),'missing eval')
    return 1/(1+math.exp(-int(v)/200))
def score(v):
    v=str(v)
    if v.startswith('+M') and v[2:].isdigit():return int(v[2:])
    if v.startswith('-M'):return 999
    return 200-int(v)/10000 if v.lstrip('-').isdigit() else 200
def order(o):return -o['floor'],-o['mean'],o['length'],o['b']
def check(doc,ms,edges,pressure):
    if ms==2100:require(doc.get('criterion')=='maximin','missing maximin criterion')
    require(doc['base']==BASE and doc['ms']==ms and doc['rows'],'wrong snapshot or time')
    seen={};positions={}
    for row in doc['rows']:
        h=row['p'];p=bytes.fromhex(h);old=row['old']
        require(len(p) in (2,4) and p[0]==112 and h not in seen and len(set(p))==len(p) and max(p)<225,'invalid opening')
        require(set(row['need'])<=set(row['order']),'invalid pending replies')
        if edges:
            e=edges[h]
            require((e['b'],e['need'],e['order'])==(old,row['need'],row['order']),'wrong previous edge')
            r=pressure[h[:4]]
            count=r['pending'] if len(p)==2 else next(x['pending'] for x in r['white4'] if x['white']==co(p[-1]))
            require(count==row['pending'],'wrong pending count')
        opts=row['options'];moves={o['b']:o for o in opts}
        require(len(moves)==len(opts)==4 and old in moves and moves[old]['ws']==row['order'],'missing incumbent or duplicated candidate')
        for o in opts:
            b=o['b']
            require(0<=b<225 and b not in p and o['shadow']==bool(row['pinned'] and b!=old),'wrong shadow flag')
            require(len(o['after'])==len(o['ws'])==len(set(o['ws']))==8,'eight replies required')
            rates=[];length=[]
            for w,z in zip(o['ws'],o['after']):
                q=p+bytes((b,w));actual=bytes.fromhex(z['q'])
                k=position(q)
                require(len(q)==len(set(q)) and max(q)<225 and position(actual)==k,'wrong response position')
                require(positions.setdefault(k,z)==z,'inconsistent transposition')
                value=z['value']
                require(value['ms']==ms and value['move'] not in q and 0<=value['move']<225 and
                        math.isclose(rate(value['eval']),value['rate'],rel_tol=1e-12,abs_tol=1e-15),'invalid response score')
                rates.append(value['rate']);length.append(score(value['eval']))
            require(min(rates)==o["floor"] and math.isclose(math.fsum(rates)/8,o["mean"],rel_tol=1e-14) and math.isclose(math.fsum(length)/8,o["length"],rel_tol=1e-14),'mean, floor or tie-break changed')
        best=next(o for o in sorted(opts,key=order) if not o['shadow'])
        gain=best['floor']-moves[old]['floor']
        mean_gain=best['mean']-moves[old]['mean']
        if ms==2100:
            require(opts==sorted(opts,key=order) and best['b']==row['best'] and row['gain']==gain
                    and math.isclose(row['meanGain'],mean_gain,abs_tol=1e-14),'wrong maximin ranking')
        else:
            # Exploratory probes originally ranked by mean. Reorder the same four moves using the new rule.
            row=dict(row,options=sorted(opts,key=order),best=best['b'],gain=gain,meanGain=mean_gain)
        seen[h]=row
    require(len(positions)==doc['unique'],'wrong unique count')
    return seen
def compact(r,ms):
    return dict(ms=ms,best=r['best'],gain=r['gain'],meanGain=r['meanGain'],options=[
        dict(b=o['b'],shadow=o['shadow'],mean=o['mean'],floor=o['floor'],length=o['length'],ws=o['ws'],
             values=[{k:z['value'][k] for k in ('rate','eval','move','depth')} for z in o['after']])
        for o in r['options']])
def pack(folder):
    ref=folder.parent/'v65';edges=pressure={};profile=None;rows={};hashes={};batches=[]
    if (ref/'current.json').is_file():
        cur=read(ref/'current.json');release=ref/cur['release']
        require(cur==read(ref/'sealed-result.json') and cur['sha256']==sha(release/'delta.json')==BASE,'wrong v65')
        edges={x['path']:x for x in read(release/'edges.json')['open'] if len(x['path'])<=8}
        pressure={x['h']:x for x in read(release/'pressure.json')['rows']}
        profile=read(release/'delta.json')['profile']
    initial={};final={}
    for name,ms in [('initial',800),('remaining-initial',800),('maximin',2100)]:
        src=folder/(name+'.json')
        if ms==800 and not src.exists():continue
        doc=read(src)
        if profile is None:profile=doc['profile']
        require(doc['profile']==profile,'profile mismatch')
        data=check(doc,ms,edges,pressure)
        hashes[src.name]=sha(src)
        if ms==800:
            require(not (data.keys()&initial.keys()),'repeated initial position')
            initial.update(data)
        else:
            final=data
        batches.append(dict(name=name,n=len(data),ms=ms,unique=doc['unique'],options=sum(len(r['options']) for r in data.values())))
    require((not edges or edges.keys()==final.keys()) and initial.keys()<=final.keys(),'incomplete maximin table')
    for h,r in final.items():
        keys=('old','order','need','pinned','pending')
        stages=[]
        if h in initial:
            x=initial[h]
            require(all(x[k]==r[k] for k in keys) and
                    {o['b']:o['ws'] for o in x['options']}=={o['b']:o['ws'] for o in r['options']},'different stage setup')
            stages.append(compact(x,800))
        stages.append(compact(r,2100))
        rows[h]=dict(p=list(bytes.fromhex(h)),**{k:r[k] for k in keys},stages=stages)
    for label in ('maxproof','decisions'):
        offset=sum('trial' in row for row in rows.values())
        plan=folder/label/'selected.json';tested=folder/label/'tested.json'
        if plan.exists() or tested.exists():
            results=read(tested) if tested.exists() else dict(base=BASE,rows=[])
            selected=read(plan) if plan.exists() else results
            require(selected['base']==BASE==results['base'] and len(results['rows'])<=len(selected['rows']),'trial source')
            for path in [plan,tested]:
                if path.exists():hashes[str(path.relative_to(folder))]=sha(path)
            for i,x in enumerate(selected['rows']):
                h=x['p'];r=rows[h];s=r['stages'][-1]
                o=next(o for o in s['options'] if o['b']==s['best'])
                require(x['b']==s['best'] and x['old']==r['old'] and x['gain']==s['gain'] and all(x[k]==o[k] for k in ('mean','floor','ws')) and set(x['missing'])<=set(o['ws']),'trial mapping')
                entry=dict(index=offset+i+1,missing=x['missing'])
                if i<len(results['rows']):
                    y=results['rows'][i]
                    require(all(y[k]==v for k,v in x.items()) and set(y['left'])<=set(x['missing']) and bool(y['claim'])==(not y['left']),'trial result')
                    entry['left']=y['left']
                    if y['claim']:
                        entry['proof']={k:y['claim'][k] for k in ('nodes','digest')}
                require('trial' not in r,'duplicate trial')
                r['trial']=entry
    if (folder/'nested.json').exists() and (folder/'second/tested.json').exists():
        extended=read(folder/'nested.json')
        sub={r['p']:r for r in extended['rows']}
        final={r['p']:r for r in read(folder/'second/tested.json')['rows']}
        for path in ['nested.json','second/tested.json']:hashes[path]=sha(folder/path)
        for top in extended['parents']:
            base=top['a']
            parent=rows[base[:4]]
            branch=next(o for o in parent['stages'][-1]['options'] if o['b']==int(base[4:],16))
            require(branch['ws']==top['ws'] and branch['shadow']==top['shadow'],'nested order')
            branch['deep']=[]
            for j,w in enumerate(top['ws']):
                h=base+bytes([w]).hex()
                z=sub[h];x=min(z['options'],key=order)
                require(x['b']==z['best']==top['b5'][j] and x['floor']==top['floors'][j] and len(x['ws'])==8,'nested score')
                row=dict(b=x['b'],floor=x['floor'],low=[v for v,k in zip(x['ws'],x['after']) if k['value']['rate']==x['floor']])
                if not top['shadow']:
                    require(final[h]['b']==x['b'] and final[h]['ws']==x['ws'],'tested move')
                    row['left']=final[h]['left']
                branch['deep'].append(row)
    pinfile=folder/'pins.json'
    if pinfile.exists():
        pins=read(pinfile);hashes[pinfile.name]=sha(pinfile)
        require(all(pins[h]==(x['old'] if x['pinned'] else None) for h,x in rows.items()),'fixed opening mismatch')
    listed=folder/'list.json'
    if listed.exists():
        plan=read(listed);hashes[listed.name]=sha(listed)
        require(all(all(rows[x['p']][k]==v for k,v in x.items() if k!='p') for x in plan if x['p'] in rows),'plan mismatch')
        require(set(rows)=={x['p'] for x in plan},'unlisted case')
    return dict(rows=list(rows.values()),batches=batches,base=BASE,profile=profile,hashes=hashes,scope=len(edges) or None)
if __name__=='__main__':
    default=next((d for d in [HERE,HERE/'v66',HERE.parent/'v66',HERE.parent/'bundle60'/'v66'] if (d/'maximin.json').is_file()),HERE/'v66')
    a=argparse.ArgumentParser()
    a.add_argument('data',type=Path,nargs='?',default=default)
    a.add_argument('--out',type=Path,default=HERE/'Opening-v66.html')
    args=a.parse_args();db=pack(args.data.resolve())
    payload=json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    args.out.write_text((HERE/'opening.html.in').read_text().replace('__PAYLOAD__',payload))
    print(db['batches'],'scope',db['scope'],'fixed',sum(r['pinned'] for r in db['rows']))
    for r in sorted(db['rows'],key=lambda r:-r['stages'][-1]['gain']):
        s=r['stages'][-1];print(' '.join(map(co,r['p'])),co(r['old']),co(s['best']),round(100*s['gain'],3),'pp',len(r['stages']))

