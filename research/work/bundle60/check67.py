"""Offline check of the H8 E11 I7 comparison branch. Structural replay alone does not adjudicate VCF leaves."""
import argparse,sys,itertools,gzip,json,hashlib
from collections import defaultdict,Counter
from pathlib import Path
from functools import reduce
from operator import or_

HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/'v66/nested.json').exists() else HERE.parent/'bundle60'
sys.path.insert(0,str(ROOT))
from opening66 import BASE,PROFILE,cases,read,require,key,point
from nestedcheck66 import branches,verify
from release50 import ranks,validate8,key as rankkey,split
import attemptcheck66

S=ROOT/'v66';D=ROOT/'v67'
A=bytes.fromhex('704080')
def seq(p):return ' '.join(map(point,p))
def unpack(f):return json.loads(gzip.decompress(f.read_bytes()))
def linked(p,b,w):return p+bytes([b,w])

def baseline(details=False):
    table=read(S/'nested.json')
    parents=branches(S,cases(ROOT))
    verify(table,read(S/'nested-choices.json'),parents)
    lead,= [g for g in table['parents'] if not g['shadow']]
    require(lead['a']==A.hex() and lead['bound']==1,'unexpected Black 3')
    group=[r for r in table['rows'] if r['p'].startswith(A.hex())]
    require([bytes.fromhex(r['p']) for r in group]==[A+bytes([w]) for w in lead['ws']],'White 4 order')
    attemptcheck66.check()
    trials={r['p']:r for r in read(S/'second/tested.json')['rows']}
    require(set(trials)=={r['p'] for r in group},'second roster')
    ready=set();missing=defaultdict(list);certified=defaultdict(list)
    for r in trials.values():
        p=bytes.fromhex(r['p'])
        for w in r['ws']:
            q=linked(p,r['b'],w);k=key(q)
            if w in r['left']:missing[k].append(q)
            else:ready.add(k)
    for label in read(S/'complete.json')['labels']:
        folder=S/label/'children'
        for h in read(folder/'plan.json')['tasks']:
            if not h.startswith(A.hex()):continue
            for c in unpack(folder/(h+'.json.gz'))['proofs']:
                certified[key(bytes(c['graph']['path']))].append(c)
    require(not (set(missing)&(set(certified)|ready)),'unapplied root proof')
    merged=[list(map(seq,v)) for v in missing.values() if len(v)>1]
    print('v66 second | reported covered',len(ready),'root receipts',len(ready&set(certified)),
          'remaining',sum(map(len,missing.values())),'distinct',len(missing),'shared',merged)
    # Compare all combinations of Black 5 moves tied for best minimum.
    boards={};allq=defaultdict(list);fields=[]
    for r in group:
        p=bytes.fromhex(r['p']);field=[]
        for o in r['options']:
            if o['shadow'] or o['floor']!=r['options'][0]['floor']:continue
            mask=0
            for w in o['ws']:
                q=linked(p,o['b'],w);k=key(q);allq[k].append(q)
                if k not in ready and k not in certified:
                    mask|=1<<boards.setdefault(k,len(boards))
            field.append((o['b'],mask))
        fields.append(field)
    costs=Counter();plans={}
    for choice in itertools.product(*fields):
        cost=reduce(or_,(v for b,v in choice)).bit_count()
        costs[cost]+=1;plans.setdefault(cost,[b for b,v in choice])
    first=min(costs)
    require(sum(map(len,missing.values()))==22 and len(missing)==21 and
            len(ready)==42 and len(ready&set(certified))==30,'v66 baseline')
    print('tied Black 5 options',sum(map(len,fields)),'White 6 entries',sum(map(len,allq.values())),
          'distinct',len(allq),'plans',sum(costs.values()),'best',first,'plans at best',costs[first],
          'example',seq(plans[first]))
    if details:
        print('cost histogram',sorted(costs.items()))
        for k,paths in allq.items():
            if len(paths)>1:print('shared',list(map(seq,paths)),'reported covered',k in ready or k in certified)
    return dict(lead=lead,group=group,ready=ready,missing=missing,certified=certified,allq=allq)

INPUTS={'nested.json':'d90bc5d655515c5e68bd0f26b778894fe55cb2ce291e0938cf96c3a241438873',
        'second/tested.json':'3a105e42f0eea429192fd441ac28fa455c85d9a6e09a355ae63bc8d5c8e4f848',
        'complete.json':'b0187a028d56c39bc6363e00ceceb851c02e659a24446af30f52cf580390c4ab'}

def make_verifier(prefix,certified,judge):
    registered={};profile=bytes.fromhex(PROFILE)
    def register(k,ws):
        require(registered.setdefault(k,ws)==ws,'conflicting frozen replies '+str(k))
    for values in certified.values():
        for c in values:
            for h,ws in ranks(c['graph']).items():register(h,ws)
    def digest(g):
        used=ranks(g)
        for h,ws in used.items():register(h,ws)
        return validate8(g,used,profile,35).hex()
    def verify_cert(c,ply):
        g=c['graph'];p=bytes(g['path'])
        require(len(p)==ply and p[:2]==prefix[:2] and c['nodes']==len(g['nodes']) and
                digest(g)==c['digest'],'invalid certificate or path')
        if judge:
            V,ref,pins=judge
            for i in range(2,ply,2):
                pin=pins.get(V.board(p[:i]))
                require((not pin or pin[0]==p[i]) and V.in_area(p[i],p[:i]) and
                        V.in_area(p[i+1],p[:i+1]) and
                        p[i+1] in (V.check_action(ref,p[:i],p[i]) or []),'illegal prefix')
            require(V.verify_phase(ref,g,p,8,ranks(g),pins,max_ply=35)==c['nodes'],'referee replay')
        return p
    return register,verify_cert,digest,registered

def replay(prior,doc,support,parents,main,details=False,judge=None):
    require(doc['base']==BASE and doc['profile']==PROFILE and doc['inputs']==INPUTS and
            all(hashlib.sha256((S/f).read_bytes()).hexdigest()==v for f,v in INPUTS.items()),
            'changed v66 inputs')
    register,verify_cert,digest,registered=make_verifier(A,prior['certified'],judge)
    lead=prior['lead'];register(rankkey(A)[1],lead['ws'])
    scope=[]
    for r in prior['group']:
        for i,o in enumerate(r['options']):
            if o['floor']!=1:continue
            p=bytes.fromhex(r['p']);a=p+bytes([o['b']])
            require(not o['shadow'] and o['mean']==1 and len(o['ws'])==len(o['after'])==8 and
                    all(z['value']['rate']==1 for z in o['after']),'non-maximin candidate')
            register(rankkey(a)[1],o['ws'])
            scope.append((p,i,o))
    require(len(doc['rows'])==len(scope)==31 and len(prior['allq'])==238 and
            sum(map(len,prior['allq'].values()))==248,'incomplete candidate set')
    provided={}
    for c in support:
        q=verify_cert(c,6);k=key(q)
        require(k in prior['allq'] and k not in provided,'out-of-scope or duplicate support')
        provided[k]=c['digest']
    require(prior['ready']<=set(provided),'previously covered reply lost')
    for k in prior['ready']&set(prior['certified']):
        require(provided[k] in {t['digest'] for t in prior['certified'][k]},'changed reused White 6 subtree')
    roots={}
    for c in parents:
        p=verify_cert(c,4);g=c['graph'];head=g['nodes'][0]
        require(p.startswith(A) and 'white' in head and c['digest'] not in roots,
                'off-scope or duplicate parent')
        roots[c['digest']]=(p,head['black'],head['order'])
        for w in head['order']:
            child=split(g,w)
            require(provided.get(key(bytes(child['path'])))==digest(child),'support digest mismatch')
    options=defaultdict(list);links=Counter();remaining=set()
    for row,(p,i,o) in zip(doc['rows'],scope):
        require(row['p']==p.hex() and row['b']==o['b'] and row['ws']==o['ws'],'wrong White 4 or Black 5')
        left=[]
        for w in o['ws']:
            q=linked(p,o['b'],w);k=key(q)
            if k not in provided:left.append(w);remaining.add(k)
            else:links[k]+=1
        require(row['left']==left,'reported White 6 gaps disagree with certificates')
        claim=row['claim']
        if left:require(claim is None,'unproved parent')
        else:require(roots.pop(claim,None)==(p,o['b'],o['ws']),'wrong parent claim')
        options[p[-1]].append((len(left),i,row))
    require(not roots and set(links)==set(provided) and len(remaining)+len(links)==238,
            'unlinked certificate')
    top=[min(options[w],key=lambda item:item[:2])[2] for w in lead['ws']]
    require(len(main)==int(all(not t['left'] for t in top)),'incorrect Black 3 status')
    for c in main:
        p=verify_cert(c,2);g=c['graph'];head=g['nodes'][0]
        require(p==A[:2] and head['black']==A[2] and head['order']==lead['ws'],'wrong Black 3')
        for w in lead['ws']:
            child=split(g,w)
            require(digest(child)==min(options[w],key=lambda item:item[:2])[2]['claim'],'unlinked Black 5')
    chosen=set();current=set()
    for w,t in zip(lead['ws'],top):
        p=bytes.fromhex(t['p']);original=options[w][0][2]
        chosen.update(key(linked(p,t['b'],x)) for x in t['left'])
        current.update(key(linked(p,original['b'],x)) for x in original['left'])
        print('White 4',point(w),'Black 5',point(t['b']),'covered',8-len(t['left']),
              'left',seq(t['left']) or '-', 'original',point(original['b']),8-len(original['left']))
        if details:
            for n,i,r in options[w]:print('  v66 rank',i+1,point(r['b']),8-n,'left',seq(r['left']) or '-')
    print('all options | covered',sum(links.values()),'/ 248, distinct',len(links),
          '/ 238, missing',len(remaining),'complete Black 5 parents',len(parents),'/ 31')
    print('chosen | White 4 complete',sum(not t['left'] for t in top),'/ 8, gaps',
          sum(len(t['left']) for t in top),'distinct',len(chosen),'v66 choices now missing',len(current))
    print('Black 3 receipts',len(main),'nodes by file (overlap possible)',
          [sum(x['nodes'] for x in rows) for rows in (support,parents,main)],
          'registered ranks',len(registered),'with referee' if judge else 'structural replay only')
    return top

def j7(row,support,judge=None):
    p=bytes.fromhex('70616281')
    table=read(S/'maximin.json')['rows']
    r,=[x for x in table if x['p']==p.hex()]
    parent,=[x for x in table if x['p']==p[:2].hex()]
    o=r['options'][0];b=o['b'];ws=o['ws']
    require(parent['best']==p[2] and p[3] in parent['order'] and
            r['best']==b==113 and not o['shadow'] and o['floor']==1 and len(ws)==8,
            'incorrect J7 maximin reference')
    require(row['p']==p.hex() and row['b']==b and row['ws']==ws,'changed J7 line')
    trial,=[x for x in read(S/'decisions/tested.json')['rows'] if x['p']==p.hex()]
    past=defaultdict(list)
    for name in read(S/'complete.json')['labels']:
        directory=S/name/'children'
        for h in read(directory/'plan.json')['tasks']:
            if not h.startswith(p.hex()):continue
            for c in unpack(directory/(h+'.json.gz'))['proofs']:
                past[key(bytes(c['graph']['path']))].append(c)
    register,verify_cert,digest,registered=make_verifier(p,past,judge)
    register(rankkey(p[:3])[1],parent['order'])
    register(rankkey(p+bytes([b]))[1],ws)
    targets={key(linked(p,b,w)):w for w in ws}
    receipts={}
    for c in support:
        k=key(verify_cert(c,6))
        require(k in targets and k not in receipts,'duplicate or out-of-scope J7 receipt')
        receipts[k]=c['digest']
    for k in set(past)&set(targets):
        require(receipts.get(k) in {t['digest'] for t in past[k]},'changed reused J7 subtree')
    left=[w for w in ws if key(linked(p,b,w)) not in receipts]
    require(row['left']==left and set(left)<=set(trial['left']),'incorrect J7 obligations')
    claim=row['claim']
    if left:require(claim is None,'unproved J7 parent')
    else:
        require(claim and verify_cert(claim,4)==p,'missing J7 parent')
        g=claim['graph'];head=g['nodes'][0]
        require(head['black']==b and head['order']==ws,'wrong J7 parent')
        for w in ws:
            require(digest(split(g,w))==receipts[key(linked(p,b,w))],'J7 support digest mismatch')
    print('J7 |',seq(p+bytes([b])),'v66 covered',8-len(trial['left']),'covered',len(receipts),
          'left',seq(left) or '-', 'support nodes',sum(c['nodes'] for c in support),
          'parent nodes',claim['nodes'] if claim else 0,'registered ranks',len(registered))
    return row

def manifest(meta):
    require(meta['base']==BASE and meta['profile']==PROFILE and meta['inputs']==INPUTS,'incorrect snapshot')
    require(set(meta['coverage'])=={'support','support-J7','main'},'coverage scope')
    for name,record in meta['coverage'].items():
        raw=(D/(name+'.json.gz')).read_bytes();rows=json.loads(gzip.decompress(raw))
        require(record==dict(sha256=hashlib.sha256(raw).hexdigest(),graphs=len(rows),
                             nodes=sum(t['nodes'] for t in rows)),'coverage receipt '+name)
    labels=meta['labels']
    require(len(set(labels))==len(labels) and {'retry','safety','spread','breadth'}<=set(labels),
            'missing or duplicate trials')
    active=read(ROOT/'v65/result/frontier.json')['paths']
    require(len(set(meta['overlap']))==len(meta['overlap']) and set(meta['overlap'])<=set(active),
            'overlap outside the v65 frontier')
    require(meta['closed']==len({t['p'] for t in read(D/'final.json')['rows'] if t['claim']}),
            'incorrect White 4 completion count')
    print('verified coverage hashes and counts, reported v65 overlap',len(meta['overlap']))

def check(details=False,baseline_only=False,judge=False,lane='both'):
    prior=baseline(details)
    if baseline_only:return prior
    env=None
    if judge:
        sys.path.insert(0,str(Path.cwd()))
        import source_h8_rapfi_width_v21 as V
        gate=read(ROOT/'gate49/index.json')
        require(hashlib.sha256(Path(V.__file__).read_bytes()).hexdigest()==gate['driver'] and
                hashlib.sha256(Path('course-proof').read_bytes()).hexdigest()==gate['judge'],'referee identity')
        env=V,V.Referee(),V.proof_pins(True)
    try:
        results={}
        if lane!='j7':
            results['e11']=replay(prior,read(D/'final.json'),unpack(D/'support.json.gz'),
                                  unpack(D/'final.json.gz'),unpack(D/'main.json.gz'),details,env)
        if lane!='e11':
            results['j7']=j7(read(D/'final-J7.json'),unpack(D/'support-J7.json.gz'),env)
        if lane=='both' and (D/'verification.json').exists():manifest(read(D/'verification.json'))
        return results
    finally:
        if env:env[1].close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--details',action='store_true')
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--judge',action='store_true')
    parser.add_argument('--lane',choices=('e11','j7','both'),default='both')
    args=parser.parse_args()
    check(args.details,args.baseline,args.judge,args.lane)
