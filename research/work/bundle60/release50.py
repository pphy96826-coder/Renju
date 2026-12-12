"""Independent replay of appended ranked proofs and the updated manifest."""
from check import *
sys.path.insert(0,str(D/"src"))
from width49 import validate8
from collections import Counter
import copy
W=D/'v50'
def key(q):return q[:2].hex(),B.raw(q).hex()
def read50(p):return json.loads((W/p).read_bytes())
def folder():return W/read50('current.json')['release']
def view_data():
    for f in (D/'width8/fold3',folder()):
        meta=json.loads((f/'index.json').read_bytes())
        for part in meta['parts']:
            blob=(f/part['file']).read_bytes()
            demand(hashlib.sha256(blob).hexdigest()+'.json.gz'==part['file'],'hash')
            for row in json.loads(gzip.decompress(blob)):
                g=row['graph'];p=bytes(g['path'])
                if len(p)!=4:continue
                demand(validate8(g,ranks(g),bytes.fromhex(meta['profile']),35).hex()==row['digest'],'viewer digest')
                yield row
def verify_release(profile,scope,parents,old,active,by_digest,r8,prev,V,ref,pins):
    dest=folder()
    def obj(f):return json.loads((dest/f).read_bytes())
    m=obj('delta.json');index=obj('index.json');report=obj('pressure.json')
    demand(m['profile']==profile.hex()==index['profile']==report['profile'],'ranked profile')
    carried=set(m.get('reused',active))
    demand(carried<=active and len(carried)==len(m.get('reused',active)),'reused ids')
    demand(m['previous']==digest(D/'width8/fold4/delta.json') and m['carried']==len(carried),'predecessor')
    supp=obj('extra.json')
    demand(len(supp)==m['extra'],'append')
    for p,ws,method in supp:
        q=bytes.fromhex(p);k=key(q);prior=prev.get(k,[])[:8]
        demand(len(q)%2 and len(q)==len(set(q)) and max(q)<225 and len(ws)==len(set(ws))==8 and not set(q)&set(ws) and all(0<=w<225 for w in ws),'rank range')
        demand(r8.get(k,ws)==ws and ws[:len(prior)]==prior,'prefix')
        r8[k]=ws
    def check(x,stage=False):
        g=x['graph'];p=bytes(g['path']);h=key(p)[0];r=ranks(g)
        demand((len(p) in (4,6) if stage else key(p) in parents) and p[0]==112 and p[1] in scope['order'] and key(p[:4]) in parents,'position')
        demand(all(p[j] in r8[key(p[:j])] for j in range(3,len(p),2)),'prefix legality')
        demand(all(r8[h,k]==v for k,v in r.items()),'rank binding')
        demand(x['nodes']==len(g['nodes']) and x['digest']==validate8(g,r,profile,35).hex(),'proof structure')
        if V:
            for i in range(2,len(p),2):
                a=V.board(p[:i]);b=p[i]
                demand((a not in pins or pins[a][0]==b) and V.in_area(b,p[:i]) and V.in_area(p[i+1],p[:i+1]) and p[i+1] in (V.check_action(ref,p[:i],b) or []),'prefix verification')
            demand(V.verify_phase(ref,g,p,8,r,pins,max_ply=35)==len(g['nodes']),'full replay')
        return p
    proofs={};origins={}
    for name in m['stages']:
        meta=read50(name+'/index.json')
        blob=(W/name/'proved.json.gz').read_bytes()
        demand(meta['profile']==profile.hex() and hashlib.sha256(blob).hexdigest()==meta['hash'],'stage')
        items=json.loads(gzip.decompress(blob))
        demand(len(items)==len(meta['proofs']),'stage size')
        for row in items:
            p=check(row,True);demand(meta['proofs'][group(p)]==row['digest'] and proofs.get(p,row)==row,'stage receipt')
            proofs[p]=row;origins.setdefault(p.hex(),name)
    demand(origins==m['origins'],'origins')
    rootset=set();n=0;new_ids=set()
    reachable=set().union(*(by_digest[t] for t in carried))
    def visit(g,q,i,seen):
        if i in seen:return
        seen.add(i)
        z=g['nodes'][i]
        if 'white' not in z:return
        if key(q) in parents:reachable.add(key(q));inside.add(key(q))
        for w,j in z['white'].items():visit(g,q+bytes([z['black'],int(w)]),j,seen)
    for part in index['parts']:
        data=(dest/part['file']).read_bytes();demand(hashlib.sha256(data).hexdigest()+'.json.gz'==part['file'],'archive')
        rows=json.loads(gzip.decompress(data))
        demand(len(rows)==part['proofs'] and sum(x['nodes'] for x in rows)==part['nodes'],'block')
        for row in rows:
            p=check(row);demand(key(p) not in rootset and row['digest'] not in carried|new_ids,'duplicate')
            if len(p)==4:demand(proofs[p]==row,'unbound stage')
            new_ids.add(row['digest'])
            inside=set();visit(row['graph'],p,0,set());by_digest[row['digest']]=inside
            rootset.add(key(p));n+=row['nodes']
    demand(len(rootset)==m['new']==index['roots'] and m['roots']==len(carried)+len(rootset) and n==index['nodes'],'new only')
    registered={key(bytes.fromhex(p)) for p in obj('parent-paths.json')}
    demand(old<=registered and reachable==registered and len(registered)==m['parents']==index['expanded'],'coverage')
    todo=obj('frontier.json')['paths'];kp=set()
    for path in todo:
        q=bytes.fromhex(path);kp.add(key(q))
        demand(q[0]==112 and q[1] in scope['order'] and len(q)==len(set(q)) and not len(q)%2 and all(q[j] in r8[key(q[:j])] for j in range(3,len(q),2)),'unranked task')
    demand(len(kp)==len(todo)==report['pending']==m['missing']==index['frontier'] and not kp&registered,'frontier')
    if 'relay' in m:
        earlier=read50('release2/frontier.json')['paths']
        baseline={key(bytes.fromhex(p)) for p in earlier}
        demand(kp<=baseline and len(baseline-kp)==m['relay'],'monotone progress')
        from evidence50 import evidence
        evidence(r8,profile,kp,baseline,V,ref,pins)
    demand(report['open']==m['open']==len(parents)-m['parents']-m['bypassed'] and not report['verified'],'root state')
    visible={group(r['graph']['path']):r for r in view_data()}
    confirmed=set()
    demand([k['white'] for k in report['rows']]==[group([w]) for w in scope['order']],'root order')
    for r in report['rows']:
        h=r['h']
        demand(sum(x[0]==h for x in registered)==r['closed'] and sum(x[0]==h for x in kp)==r['pending'],'opening')
        demand(len(r['white4'])==8,'responses')
        for entry in r['white4']:
            path=' '.join(['H8',r['white'],r['black'],entry['white']])
            if entry['solved']:
                g=visible[path]['graph'];s=g['nodes'][0]
                demand(entry['pending']==0 and not entry['missing'] and entry['black']==group([s['black']]) and entry['order']==group(s['order']),'viewer mismatch')
                confirmed.add(path)
    demand(confirmed==set(m['all4'])==set(visible),'published paths')
    g=next(iter(visible.values()))['graph'];bad=copy.deepcopy(g);r=ranks(g)
    del bad['nodes'][0]['white'][str(bad['nodes'][0]['order'][0])]
    try:validate8(bad,r,profile,35)
    except ValueError:pass
    else:raise ValueError('incomplete proof passed')
    print('v50 confirmed',sorted(confirmed),n,'new nodes',m['missing'],'frontier',flush=True)
    if (D/'v51/current.json').exists():
        from verify51 import expect_paths
        expect_paths(profile,scope,parents,prev,r8,registered,carried|new_ids,by_digest,V,ref,pins)
