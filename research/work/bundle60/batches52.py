"""Bind each removed board to certified subgraphs, and independently check two intersecting lanes."""
from cases52 import *
from maps51 import kind
sys.path.insert(0,str(Y/'src'))
from lines52 import tests52,D4,palette,crosses,footprints
def shape(q,d):
    tr=d['transform'];c=d['original'];b=d['move'];axes=d['axes']
    bs,ws=bytes.fromhex(d['source'][1]).split(b'\xff')
    demand(tr!=[0,0,0] and 0<=tr[0]<8 and forward(b,tr)==c and backward(c,tr)==b and kind(tr)==d['kind'] and c not in bs+ws and b not in q,'mapping')
    rot=D4[tr[0]];a=q[::2].translate(rot);w=q[1::2].translate(rot)
    def scope(u,v,m):
        return [(s,t,n,force) for (i,s,j,t),n,force in crosses(m,palette(u,v)) if [i,j]==axes]
    rule=scope(a,w,rot[b])
    demand(len(rule)==1 and rule==scope(bs,ws,c) and rule[0][2:]==(d['contacts'],d['force']),'different axes')
    sets=list(zip(footprints(a,w,rot[b]),footprints(bs,ws,c)))
    demand(sum((x&y).bit_count() for x,y in sets)==d['common'] and sum((x^y).bit_count() for x,y in sets)==d['outside_difference'],'different peripheral pattern')
def bound_sources(want):
    # Look up proposed Black moves in actual serialized subgraphs of the previous snapshot.
    active=set(read51('mapped/delta.json')['reused']);missing=set(want)
    def visit(g):
        seen=set()
        def walk(q,i):
            if i in seen:return
            seen.add(i);node=g['nodes'][i]
            if 'white' not in node:return
            missing.discard((key(q),node['black']))
            for w,j in node['white'].items():walk(q+bytes([node['black'],int(w)]),j)
        walk(bytes(g['path']),0)
    edge=read51('mapped/edges.json')['boundary']
    for x in json.loads(gzip.decompress((latest()/edge['file']).read_bytes())):visit(x['graph'])
    for d in [latest(),folder()]+[D/'width8'/v for v in ['fold4','fold3','fold2','fold1','base']]:
        for part in json.loads((d/'index.json').read_bytes())['parts']:
            for x in json.loads(gzip.decompress((d/part['file']).read_bytes())):
                if d==latest() or x['digest'] in active:visit(x['graph'])
        if not missing:break
    return missing
def evidence52(root,meta,profile,r8,rootproof,V,ref,pins):
    tests52()
    info=json.loads((root/'support.json').read_bytes());cross=load52('cross.json')
    first=load52('ten.json');labels=meta['labels'];sides=set();bindings={};guides=Counter()
    demand(all(d['profile']==profile.hex() and d['base']==meta['previous'] for d in [info,cross,first]),'predecessor')
    demand(set(labels)==set(info['labels']) and len(set(labels))==len(labels),'label lineage')
    demand(labels==info['axes']+info['standard']+[s+'-'+k for k in info['patch'] for s in ('recheck','patch')],'sources')
    initial=set(map(key51,read51('mapped/frontier.json')['paths']))
    expected={key51(h) for h in read51('mapped/frontier.json')['paths'] if len(h)==20}
    parents=set(map(key51,cross['parents']));linejobs=set()
    demand(not parents&initial and parents<=set(key51(x['path']) for x in read51('mapped/edges.json')['open']),'alternative scope')
    demand(set(map(key51,cross['candidates']))==initial|parents,'target scope')
    def verify(x):
        g=x['graph'];p=bytes(g['path']);r=ranks(g);d=x['digest']
        demand(all(r8[(p[:2].hex(),k)]==ws for k,ws in r.items()) and validate8(g,r,profile,35).hex()==d and x['nodes']==len(g['nodes']),'claim')
        if V:demand(V.verify_phase(ref,g,p,8,r,pins,max_ply=35)==x['nodes'],'task proof')
        return p
    def visit(g,q,j,seen,found):
        if j in seen:return
        seen.add(j);n=g['nodes'][j];k=key(q)
        if k in initial:found.add(k)
        for w,c in n.get('white',{}).items():visit(g,q+bytes([n['black'],int(w)]),c,seen,found)
    earlier={};family=set();covered=set();more=['selective'];proven={}
    gates={h for h,d in cross['candidates'].items() if len(h)>=16 and d and d[0]['contacts']>=4 and d[0]['force']>=11 and d[0]['common']>=6}
    demand(gates==set(load52('selective/plan.json')['tasks']),'selective scope')
    prefix_jobs=set();prefix_order={}
    if (Y/'prefix.json').exists() and root.name!='test':
        d=load52('prefix.json')
        demand(d['base']==meta['previous'] and set(d['labels'])<=set(labels),'prefix lineage')
        prefix_jobs={h for g in d['groups'] for h in g['paths']}
        demand(all(g['gain'] and (g['depth']==8 or g['depth']==6 and len(g['paths'])<=2) for g in d['groups']),'scope')
        demand(prefix_jobs<=set(load52('test/frontier.json')['paths']),'not pending')
    if 'universal-stage' in meta['stage']:
        doc,prior,rows=universal();a=bytes.fromhex(doc['a']);q=a[:-1]
        demand(doc['profile']==prior['profile']==profile.hex() and doc['base']==prior['base']==meta['previous'] and a.hex()==prior['a'],'different scope')
        demand(group(a)=='H8 E11 H9 G11 H7 H10 I9 I11 G9 H11 F11 K11 J11' and key(a) in r8,'wrong universal position')
        def near(v,j):
            dx=abs(v%15-j%15);dy=abs(v//15-j//15)
            return max(dx,dy)<=3 or (max(dx,dy)<=4 and (dx==dy or dx==0 or dy==0))
        legal={w for w in range(225) if w not in a and any(near(w,j) for j in a)}
        if V:demand(legal=={w for w in V.check_action(ref,q,a[-1]) if V.in_area(w,a)},'different generated set')
        demand(len(legal)==len(rows)==len(doc['order'])==142 and legal==set(prior['legal'])==set(doc['order']),'sweep size')
        found={}
        for row in rows:
            p=verify(row);demand(p[:-1]==a and p[-1] in legal and p[-1] not in found,'foreign child')
            found[p[-1]]=row['digest']
        demand(legal==set(found) and {group([w]):v for w,v in found.items()}==doc['children'],'missing child')
        demand(doc['method']=='universal-142' and doc['projection']==doc['order'][:8]==r8[key(a)] and doc['native']==doc['projection'][:2] and group(doc['native'])=='F9 A15','malformed projection')
        demand(any(s==a.hex() and ws==doc['projection'] and source==doc['method'] for s,ws,source in json.loads((root/'extra.json').read_bytes())),'missing method')
        edge=json.loads(gzip.decompress((Y/'full-edge'/(q.hex()+'.json.gz')).read_bytes()))['proofs'][0]
        demand(edge['digest']==doc['digest'] and edge['graph']['nodes'][0]['black']==a[-1] and edge['graph']['nodes'][0]['order']==doc['projection'],'projection witness')
        more.append('all-hard')
        print('universal coverage',len(found),'in zone',doc['tactical'],'tactical',flush=True)
    for name in meta['stage']:
        f=Y/name;ix=load52(f/'index.json');blob=(f/'proved.json.gz').read_bytes()
        demand(ix['profile']==profile.hex() and hashlib.sha256(blob).hexdigest()==ix['hash'],'stage hash')
        rows=json.loads(gzip.decompress(blob));demand(len(rows)==len(ix['proofs']),'stage size')
        for x in rows:
            p=verify(x);demand(ix['proofs'][group(p)]==x['digest'],'stage binding')
            if len(p)==4:proven[p.hex()]=x['digest']
        more.extend(Path(h).name for h in ix['labels'])
    demand(set(proven)==set(meta['attached']) and all(rootproof[k]==v for k,v in proven.items()),'white4 replacement')
    for name in labels+sorted(set(more)-set(labels)):
        plan=load52(name+'/plan.json');summary=load52(name+'/summary.json');found=set();counts=Counter()
        demand(plan['profile']==profile.hex() and summary['complete'] and len(plan['tasks'])==len(set(plan['tasks'])),'invalid plan')
        for h in plan['tasks']:
            x=json.loads(gzip.decompress((Y/name/(h+'.json.gz')).read_bytes()))
            q=bytes.fromhex(h);k=key(q)
            demand(x['path']==h and x['profile']==profile.hex() and all(q[i] in r8[key(q[:i])] for i in range(3,len(q),2)),'bad path')
            counts.update(tasks=1,solved=int(x['closed']),certificates=len(x['proofs']),queries=x['counts'].get('black',0))
            if name in first['labels']:
                demand(k not in family,'duplicate sibling');family.add(k)
                a=key(q[:-1]);rank=r8[a].index(q[-1]);demand(earlier.get(a,-1)<rank,'weaker first');earlier[a]=rank
            if name=='selective':
                demand(x['hints']==cross['candidates'][h][:1],'different probe')
                if x['closed']:
                    demand(x['witness'] in x['hints'] and x['proofs'][0]['graph']['nodes'][0]['black']==x['witness']['move'],'different proposal')
            if name.startswith('prefix-'):
                a=key(q[:-1]);rank=r8[a].index(q[-1]);demand(prefix_order.get(a,-1)<rank and h in prefix_jobs,'prefix order')
                prefix_order[a]=rank;prefix_jobs.remove(h)
            if name in info['axes']:
                linejobs.add(h);demand(x['hints']==cross['candidates'][h] and x['hints'],'wrong inputs')
                for d in x['hints']:shape(q,d)
            if x['counts'].get('before_engine'):
                demand(x['closed'] and not x['counts'].get('black'),'guide credit');guides[name.split('-')[0]]+=1
            if x['counts'].get('won_strong'):
                ws=r8[key(q[:-1])];demand(ws.index(x['counts']['donor'])<ws.index(q[-1]),'strong order')
            for item in x['proofs']:
                p=verify(item);demand(p.startswith(q),'foreign suffix')
                counts.update(nodes=item['nodes']);visit(item['graph'],p,0,set(),found)
            if x['closed']:
                only,=x['proofs'];demand(only['graph']['path']==list(q),'wrong winner')
                if name in meta['offset']:
                    if name.startswith('patch'):
                        rec=load52(name+'.json')['hits'][h];d=rec['hint']
                        demand(rec['digest']==only['digest'] and rec['nodes']==only['nodes'],'repair binding')
                        demand(all(bytes.fromhex(z)[:-1]==q+bytes([d['move']]) for z in rec['children']),'patch children')
                    else:d=x['witness']
                    demand(d in cross['candidates'][h] and only['graph']['nodes'][0]['black']==d['move'],'unbound local proof')
                    sides.add((tuple(d['source']),d['original']));bindings[h]=(only['digest'],d['move'])
        demand(+counts==Counter(summary['stats']),'batch total '+name)
        if name in labels:
            demand(set(map(key51,info['labels'][name]))==found,'witness list '+name);covered.update(found)
    demand(not prefix_jobs and family==expected and covered==set(map(key51,meta['closed'])),'incorrect net gains')
    demand(linejobs=={h for h,v in cross['candidates'].items() if v},'incomplete replay')
    for h,d in meta['alternatives'].items():demand(bindings[h]==(d['digest'],d['now']),'unconfirmed switch')
    demand(not bound_sources(sides),'missing donor')
    print('v52 evidence',len(family),'siblings',len(linejobs),'local queries',len(sides),'sources',len(covered),'new boards',dict(guides),flush=True)



