"""Replay the v66 trial plans, complete child sets, structural proof receipts and selected maximin decisions."""
from release50 import key,validate8,ranks,demand
from opening66 import BASE,PROFILE,ROOT,read
import gzip,json
from collections import Counter
R=ROOT/'v66'
def check():
    primary=read(R/'maximin.json')
    extra=read(R/'nested.json')
    rows={r['p']:r for r in primary['rows']+extra['rows']}
    report=read(R/'complete.json')
    demand(report['base']==BASE and report['labels']==['leaders','maxproof','follow','decisions','second'],'bad test roster')
    ledger={};seen=set();openings={};summary={}
    def examine(x,q):
        g=x['graph'];p=bytes(g['path']);reg=ranks(g)
        demand(p.startswith(q) and len(p)%2==0 and len(p)<=34 and len(g['nodes'])==x['nodes'],'bad child')
        for a,v in reg.items():
            k=(p[:2].hex(),a)
            demand(ledger.setdefault(k,v)==v,'conflicting ranks')
        demand(validate8(g,reg,bytes.fromhex(PROFILE),35).hex()==x['digest'],'structural receipt')
        return p
    for label in report['labels']:
        d=R/label
        sel=read(d/'selected.json');out=read(d/'tested.json');f=d/'children'
        plan=read(f/'plan.json');done=read(f/'summary.json')
        demand(sel['base']==out['base']==BASE and len(sel['rows'])==len(out['rows']) and plan['profile']==PROFILE,'base')
        want={};closed=set();stats=Counter()
        for t in sel['rows']:
            h=t['p'];p=bytes.fromhex(h);a=p+bytes([t['b']])
            if label!='leaders':
                r=rows[h];o=next(x for x in r['options'] if x['b']==r['best'])
                demand(t['old']==r['old'] and t['gain']==r['gain'] and all(t[k]==o[k] for k in ('b','mean','floor','ws')) and not o['shadow'],'maximin mismatch')
                if len(p)>2 and h.startswith('704080'):demand(label in ('follow','second'),'scope')
                demand(not any(b['shadow'] and h.startswith(b['a']) for b in extra['parents']),'shadow in proof')
            demand(len(set(t['ws']))==8==len(t['ws']) and set(t['missing'])<=set(t['ws']),'incomplete white')
            demand(ledger.setdefault(key(a),t['ws'])==t['ws'],'opening order')
            for v in t['missing']:
                q=a+bytes([v]);want.setdefault(key(q),q)
        jobs=[bytes.fromhex(h) for h in plan['tasks']]
        demand(len(want)==len(jobs) and {key(q):q for q in jobs}==want,'scheduled children')
        for q in jobs:
            doc=json.loads(gzip.decompress((f/(q.hex()+'.json.gz')).read_bytes()))
            demand(doc['path']==q.hex() and doc['profile']==PROFILE,'task mismatch')
            proofs=doc['proofs']
            stats.update(tasks=1,solved=int(doc['closed']),queries=doc['counts'].get('black',0),certificates=len(proofs),nodes=sum(x['nodes'] for x in proofs))
            paths=[examine(x,q) for x in proofs]
            if doc['closed']:
                demand(paths==[q],'unproved task');closed.add(key(q))
            else:demand(q not in paths,'wrong claim type')
        demand(done['complete'] and stats==Counter(done['stats']),'summary')
        for x,y in zip(sel['rows'],out['rows']):
            demand(all(y[k]==v for k,v in x.items()),'changed trial')
            p=bytes.fromhex(x['p']);a=p+bytes([x['b']])
            demand(y['left']==[w for w in x['missing'] if key(a+bytes([w])) not in closed],'child status')
            demand(bool(y['claim'])== (not y['left']),'unverified branch')
            if y['claim']:
                demand(examine(y['claim'],p)==p and y['claim']['graph']['nodes'][0]['black']==x['b'],'wrong parent')
        openings[label]={r['p'] for r in out['rows']}
        summary[label]=(len(out['rows']),sum(len(r['left']) for r in out['rows']),len(closed))
        print(label,summary[label],dict(stats))
    anchor=next(b for b in extra['parents'] if not b['shadow'])
    demand(openings['follow']==openings['second']=={anchor['a']+bytes([v]).hex() for v in anchor['ws']},'omitted White 4')
    def bymean(r):
        return min([o for o in r['options'] if not o['shadow']],key=lambda o:(-o['mean'],-o['floor'],o['length'],o['b']))['b']
    expected={r['p'] for r in primary['rows'] if bymean(r)!=r['best']}|{r['p'] for r in sorted(primary['rows'],key=lambda r:-r['gain'])[:2]}
    demand(openings['decisions']==expected and len(expected)==6,'comparison')
    print('verified order entries',len(ledger),'v65 reported overlap',report['hits'])
if __name__=='__main__':check()
