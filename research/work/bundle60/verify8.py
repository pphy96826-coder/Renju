"""Offline verification of ranked migration and proof bundles. Run check.py first."""
from check import *
from collections import Counter
sys.path.insert(0,str(D/'src'))
from width49 import validate8
W=D/'width8'
def encode(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def read8(f):return json.loads((W/f).read_bytes())
def key(q):return q[:2].hex(),B.raw(q).hex()
def scan():
    scope=read8('scope.json');profile=bytes.fromhex(scope['id']);mf=read('r14/manifest.json');phase=mf['phases']['4']
    demand(hashlib.sha256(encode(scope['spec'])).digest()==profile and scope['spec']['width']==8 and scope['spec']['cap']==35 and scope['gate']==phase['receipt'],'profile')
    demand(scope['order'][:4]==phase['root_reps'] and len(set(scope['order']))==8 and set(scope['order'])<=set(scope['reps']) and len(scope['reps'])==11,'root ranking')
    ranks4={};active_ranks={};r8={};tasks=set();parents=set()
    for w in scope['order'][:4]:
        h=bytes([112,w]).hex();g=archive(phase['results'][h]['receipt'])['graph']
        prev=read('end-13/checkpoint/width-v21/'+h+'-progress.json')['ranks']
        prev.update(read('gate49/'+h+'-delta.json'))
        active_ranks.update({(h,k):ws for k,ws in prev.items()})
        ranks4.update({(h,k):v for k,v in ranks(g).items()})
        seen=set()
        def walk(q,i):
            if i in seen:return
            seen.add(i);s=g['nodes'][i]
            if 'white' not in s:return
            parents.add(key(q));a=q+bytes([s['black']])
            for v,j in s['white'].items():walk(a+bytes([int(v)]),j)
        walk(bytes(g['path']),0)
    def bind(q,v):
        k=key(q);old=active_ranks.get(k,[])[:8]
        demand(len(q)%2 and len(set(q))==len(q) and max(q)<225 and len(v)==len(set(v))==8 and not set(q)&set(v) and all(type(x)==int and 0<=x<225 for x in v),'bad width')
        demand(v[:len(old)]==old and r8.get(k,v)==v,'previous prefix')
        r8[k]=v
    rows=read8('pilot.json')['rows'];c=Counter()
    for f in sorted((W/'chunks').glob('*.json')):
        z=read8(f);demand(z['profile']==profile.hex() and z['name']==f.stem,'chunk')
        rows.extend(z['rows'])
    for row in rows:
        q=bytes.fromhex(row['p'])+bytes([row['b']]);v=row['ord'];k=key(q)
        demand(k not in tasks and v[:4]==ranks4[k],'order');tasks.add(k);bind(q,v)
        demand(set(row['leaves'])<=set(map(str,v[4:])),'delta children')
        c['added']+=len(v[4:]);c['leaves']+=len(row['leaves']);c['nodes']+=1;c[row['method']]+=1
    demand(tasks==set(ranks4) and all(v==read8('extraction.json')['stats'][k] for k,v in c.items()),'extraction')
    roots=read8('top.json')['roots'];demand([bytes.fromhex(r['p'])[1] for r in roots]==scope['order'],'top')
    top4=set()
    for i,r in enumerate(roots):
        q=bytes.fromhex(r['p']);a=q+bytes([r['b']]);bind(a,r['ord']);parents.add(key(q))
        for w in r['ord'][4 if i<4 else 0:]:top4.add(a+bytes([w]))
    demand(len(top4)==48,'opening count')
    for x in read8('openings.json')['targets']:
        row=x['candidates'][0];q=bytes.fromhex(row['p']);top4.remove(q);parents.add(key(q));bind(q+bytes([row['b']]),row['ord'])
    demand(not top4,'missing candidate')
    print('ranked',len(tasks),'delta White moves',c['added'],'tactical',c['leaves'],flush=True)
    judge='--judge' in sys.argv
    if judge:
        sys.path.insert(0,str(Path.cwd()))
        import source_h8_rapfi_width_v21 as V
        demand(digest(Path(V.__file__))==scope['spec']['verifier'] and digest(Path('course-proof'))==scope['spec']['scope']['referee'],'driver changed')
        ref=V.Referee();pins=V.proof_pins(True)
    digests={};base=[];covered=set();by_digest={}
    def replay(label):
        idx=read8(label+'/index.json');seen=set();count=0
        demand(idx['profile']==profile.hex(),'scope')
        for part in idx['parts']:
            p=W/label/part['file']
            demand(digest(p)+'.json.gz'==part['file'],'file hash')
            data=json.loads(gzip.decompress(p.read_bytes()))
            demand(len(data)==part['proofs'] and sum(x['nodes'] for x in data)==part['nodes'],'part')
            for x in data:
                g=x['graph'];q=bytes(g['path']);rank=ranks(g);h=q[:2].hex()
                demand(key(q) in parents and q[0]==112 and q[1] in scope['order'],'not a migrated node')
                demand(all(q[i] in r8[key(q[:i])] for i in range(3,len(q),2)),'root prefix')
                demand(all(r8[(h,k)]==ws for k,ws in rank.items()),'rank mismatch')
                demand(validate8(g,rank,profile,35).hex()==x['digest'] and len(g['nodes'])==x['nodes'],'bad proof')
                demand(x['digest'] not in seen,'duplicate proof')
                seen.add(x['digest']);count+=x['nodes']
                if judge:demand(V.verify_phase(ref,g,q,8,rank,pins,max_ply=35)==x['nodes'],'referee')
                visited=set();inside=set()
                def walk(q,i):
                    if i in visited:return
                    visited.add(i);s=g['nodes'][i]
                    if 'white' not in s:return
                    if key(q) in parents:inside.add(key(q))
                    a=q+bytes([s['black']])
                    for v,j in s['white'].items():walk(a+bytes([int(v)]),j)
                walk(q,0)
                digests[x['digest']]=key(q);by_digest[x['digest']]=inside;covered.update(inside)
                if label=='base':base.append([len(base),x['digest'],x['nodes']])
        demand(len(seen)==idx['roots'] and count==idx['nodes'],'totals')
        # fold1 tracked entry points. Its five skipped parents still had explicit
        # witnesses *inside* other proofs, subsequently indexed by fold2.
        represented=idx['expanded']+(sum(x.get('bypassed',0) for x in idx['stats'].values()) if label=='fold1' else 0)
        demand(len(covered)==represented and not any(len(bytes.fromhex(h[1]))==3 for h in covered),'scope or missed parent')
        print(label,len(seen),'replayed roots',count,'nodes including overlaps',len(covered),'covered positions',flush=True)
        return seen
    try:
        first=replay('base')
        if (W/'bench.json').exists():
            bench=read8('bench.json')
            demand(bench['complete'] and [[i,h,n] for i,(_,h,n) in enumerate(base[::bench['stride']])]==bench['rows'] and bench['nodes']==sum(t[2] for t in bench['rows']) and [v['workers'] for v in bench['times']]==[8,1,1,8],'benchmark cases')
        if (W/'fold1/delta.json').exists():
            delta=read8('fold1/delta.json');carried=set(delta['reused'])
            for p,ws,_ in read8('fold1/extra.json'):bind(bytes.fromhex(p),ws)
            second=replay('fold1')
            demand(carried<=first and not carried&second and len(carried)+len(second)==delta['roots'],'old + new')
        if (W/'fold2/delta.json').exists():
            delta2=read8('fold2/delta.json')
            for p,ws,_ in read8('fold2/extra.json'):bind(bytes.fromhex(p),ws)
            third=replay('fold2');kept=set(delta2['reused'])
            demand(kept<=carried|second and not kept&third and len(kept|third)==delta2['roots'],'carry forward')
            registered={key(bytes.fromhex(p)) for p in read8('fold2/parent-paths.json')}
            final=set().union(*(by_digest[k] for k in kept|third))
            demand(final==registered and len(final)==delta2['parents'],'reachable witnesses')
            report=read8('fold2/pressure.json');index=read8('fold2/index.json')
            demand(sum(x['pending'] for x in report['rows'])==len(read8('fold2/frontier.json')['paths'])==delta2['missing'],'pending')
            demand(report['open']==delta2['open']==len(parents)-len(registered) and report['verified']==0,'root state')
            demand(all(sum(h==x['h'] for h,_ in registered)==x['closed']==index['stats'][x['h']].get('closed',0) for x in report['rows']),'active parents')
            print('second merge',len(kept|third),'maximal roots',len(final),'certified parents',report['pending'],'pending',flush=True)
        if (W/'fold3/delta.json').exists():
            delta3=read8('fold3/delta.json')
            for p,ws,_ in read8('fold3/extra.json'):bind(bytes.fromhex(p),ws)
            new=replay('fold3')
            demand(new=={delta3['digest']} and not new&(kept|third) and delta3['retained']==len(kept|third),'new proof')
            active=kept|third|new
            final=set().union(*(by_digest[k] for k in active))
            demand(final=={key(bytes.fromhex(p)) for p in read8('fold3/parent-paths.json')} and len(final)==delta3['parents'],'final coverage')
            report=read8('fold3/pressure.json')
            solved=[(x['white'],v['white']) for x in report['rows'] for v in x['white4'] if v['solved']]
            demand(solved==[('G11','G9')] and report['verified']==0 and delta3['missing']==report['pending']==len(read8('fold3/frontier.json')['paths']),'final scope')
            demand(sum(x['pending'] for x in report['rows'])==report['pending'] and len(parents)-len(final)==report['open'],'final progress')
            add=read8('addendum/index.json');z=W/'addendum/subtrees.json.gz'
            demand(digest(z)==add['file'] and add['profile']==profile.hex() and set(add['path4'])==new,'addendum')
            records=json.loads(gzip.decompress(z.read_bytes()))
            demand(len(records)==add['count'],'supplement count')
            for x in records:
                g=x['graph'];q=bytes(g['path']);rank=ranks(g)
                demand(group(q[:4])=='H8 G11 I9 G9' and all(q[i] in r8[key(q[:i])] for i in range(3,len(q),2)),'supplement prefix')
                demand(all(r8[(q[:2].hex(),k)]==a for k,a in rank.items()),'supplement ranks')
                demand(validate8(g,rank,profile,35).hex()==x['digest'] and x['nodes']==len(g['nodes']),'supplement proof')
                if judge:demand(V.verify_phase(ref,g,q,8,rank,pins,max_ply=35)==x['nodes'],'replay')
            print('third merge',len(active),'maximal roots',len(final),'parents',report['pending'],'pending',solved,flush=True)
        if (W/'fold4/delta.json').exists():
            delta4=read8('fold4/delta.json');schedule=read8('priority-order.json')
            plan=read8('priority/plan.json');report=read8('fold4/pressure.json')
            demand(schedule['snapshot']==delta3 and schedule['profile']==delta4['profile']==profile.hex(),'priority snapshot')
            demand([k['path'] for k in schedule['rows'][:schedule['selected']]]==plan['paths'] and len(set(plan['paths']))==144,'selection')
            # Paths can transpose. Verify both path witnesses and equality of exact
            # board sets, scoped to the same opening. Never compare by depth alone.
            prior_paths=[bytes.fromhex(q) for q in read8('fold3/frontier.json')['paths']]
            picked_paths=[bytes.fromhex(x['path']) for x in schedule['rows']]
            demand(len(prior_paths)==len(picked_paths)==len(set(map(key,picked_paths))) and set(map(key,prior_paths))==set(map(key,picked_paths)),'prior frontier boards')
            for q in prior_paths+picked_paths:
                demand(q[0]==112 and q[1] in scope['order'] and len(q)%2==0 and len(q)==len(set(q)) and all(q[i] in r8[key(q[:i])] for i in range(3,len(q),2)),'unranked trajectory')
            demand(read8('priority/summary.json')['complete'] and read8('priority/summary.json')['stats']['solved']==delta4['summary']['solved'],'solver result')
            for p,ws,_ in read8('fold4/extra.json'):bind(bytes.fromhex(p),ws)
            repl=replay('fold4');cached=set(delta4['reused'])
            demand(cached<=active and not repl&cached and len(repl)+len(cached)==delta4['roots'],'cache reuse')
            current=cached|repl
            final=set().union(*(by_digest[k] for k in current))
            registered={key(bytes.fromhex(p)) for p in read8('fold4/parent-paths.json')}
            demand(final==registered and len(final)==delta4['parents'],'index correspondence')
            demand(sum(r['pending'] for r in report['rows'])==len(read8('fold4/frontier.json')['paths'])==delta4['missing'],'open tasks')
            demand(report['open']==delta4['open']==len(parents)-len(final)-delta4['bypassed'] and report['verified']==0,'scope')
            demand(all(sum(h==r['h'] for h,_ in final)==r['closed'] for r in report['rows']),'by opening')
            print('current',len(current),'maximal proofs',len(final),'parents',delta4['missing'],'pending',flush=True)
        if (D/'v50/current.json').exists():
            from release50 import verify_release
            verify_release(profile,scope,parents,final,current,by_digest,r8,active_ranks,V if judge else None,ref if judge else None,pins if judge else None)
    finally:
        if judge:ref.close()
if __name__=='__main__':scan()
