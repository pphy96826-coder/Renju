"""Check geometry and bind each accepted move to its proof on the target board."""
from verify51 import *
sys.path.insert(0,str(E/'src'));sys.path.insert(0,str(W/'src'))
from affine51 import tests,forward,backward,patch,kind
from collections import Counter
AXIS=(7,1,-1)
def mirrored(q):return bytes([112,97,98]+[forward(v,AXIS) for v in q[3:]])
def bare(p):return (p[:2].hex(),B.raw(p).hex())
def check_hint(q,d):
    tr=d['transform'];m=d['original'];target=d['move'];raw=bytes.fromhex(d['source'][1]);a,b=raw.split(b'\xff')
    demand(forward(target,tr)==m and backward(m,tr)==target and kind(tr)==d['kind'] and m not in raw and target not in q,'invalid mapped move')
    if d['mode'] in ('one','exact'):
        demand(set(forward(i,tr) for i in q[::2])==set(a) and len(b)==len(q)//2,'black alignment')
        gap=len(set(b)-{forward(i,tr) for i in q[1::2]})
        demand(gap==int(d['mode']=='one'),'white alignment')
    else:
        r={'patch5':2,'patch7':3}[d['mode']];v=d.get('anchor',q[-1])
        demand(v in q[-5:],'pivot')
        i=tr[0];t=(i,0,0)
        mark=forward(v,tr);demand(mark is not None,'invalid center')
        x=patch([forward(m,t) for m in q[::2]],[forward(m,t) for m in q[1::2]],forward(v,t),r)
        demand(x and x==patch(a,b,mark,r),'patch mismatch')
def mapped(meta,r8,profile,check):
    tests();axis=read51('local-axis.json')
    demand(axis['base']==digest(E/'result/delta.json') and axis['profile']==profile.hex(),'wrong movement seed')
    prefix=bytes([112,97,98]);ws=r8[key(prefix)];initial=read51('result/pressure.json')['rows'][0]['white4']
    demand(len(axis['pairs'])==8 and [x['w'] for x in axis['pairs']]==ws,'order')
    for x,a in zip(axis['pairs'],initial):
        other=axis['pairs'][ws.index(x['donor'])]
        demand(x['donor']==forward(x['w'],AXIS) and x['w']==other['donor'] and x['proposal']==forward(other['b'],AXIS) and x['same']==(x['b']==x['proposal']),'pair')
        demand(x['target']==r8[key(prefix+bytes([x['w'],x['b']]))] and x['source']==other['target'] and x['project']==[forward(v,AXIS) for v in x['source']] and a['black']==group([x['b']]),'target order')
    eligible=set(map(key51,read51('result/frontier.json')['paths']));reach=set();accepted={};hits=Counter()
    def visit(g,q,j,seen):
        if j in seen:return
        seen.add(j);reach.add(key(q));n=g['nodes'][j]
        for w,c in n.get('white',{}).items():visit(g,q+bytes([n['black'],int(w)]),c,seen)
    for label,index in [('reflection',None),('transfers','transforms.json'),('windows','local-windows.json')]:
        plan=read51(label+'/plan.json');counts=Counter()
        if index:
            mat=read51(index);demand(mat['profile']==profile.hex() and mat['base']==axis['base'],'wrong template source')
            demand({h for h,v in mat['candidates'].items() if v}==set(plan['tasks']),'missing tasks')
        for h in plan['tasks']:
            doc=json.loads(gzip.decompress((E/label/(h+'.json.gz')).read_bytes()));q=bytes.fromhex(h)
            demand(h==doc['path'] and doc['profile']==profile.hex(),'transfer scope')
            counts.update(tasks=1,solved=int(doc['closed']),certificates=len(doc['proofs']))
            if index:
                demand(doc['hints']==mat['candidates'][h] and key(q) in eligible,'different hint')
                for d in doc['hints']:check_hint(q,d)
            else:demand(q[:3]==prefix and mirrored(mirrored(q))==q,'bad reflection')
            for row in doc['proofs']:
                p=check(row);demand(p.startswith(q),'different anchor')
                visit(row['graph'],p,0,set());counts.update(nodes=row['nodes'])
            if doc['closed']:
                row,=doc['proofs'];n=row['graph']['nodes'][0];m=n.get('black',n.get('vcf',[None])[0])
                demand(row['graph']['path']==list(q),'wrong direct claim')
                if index:demand(doc['witness'] in doc['hints'] and doc['witness']['move']==m,'unbound move')
                accepted[h]=(row['digest'],m);hits[label]+=1
        demand(+counts==Counter(read51(label+'/summary.json')['stats']),'transfer totals')
    old=read51('result/delta.json')
    demand(set(meta['closed'])>=set(old['closed']) and set(map(key51,meta['closed']))-set(map(key51,old['closed']))==eligible&reach,'different offsets')
    for h,d in meta['alternatives'].items():
        demand(accepted[h]==(d['digest'],d['now']),'unconfirmed switch')
    print('offset checks',dict(hits),len(eligible&reach),'new exact boards',flush=True)
    return eligible&reach
