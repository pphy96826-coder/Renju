"""Recount each paired sibling job and bind every removed hole to a successful plan or a replaced strategy."""
from verify51 import *
def evidence51(meta,profile,r8,rootproof,V,ref,pins):
    def check(row):
        g=row['graph'];r=ranks(g);p=bytes(g['path']);d=row['digest']
        demand(all(r8[(p[:2].hex(),k)]==ws for k,ws in r.items()) and validate8(g,r,profile,35).hex()==d and row['nodes']==len(g['nodes']),'claim')
        if V:demand(V.verify_phase(ref,g,p,8,r,pins,max_ply=35)==row['nodes'],'task proof')
        return p
    done=set();initial=set();earlier={};guided=Counter();allsets=set()
    family=read51('family.json');repairs=read51('repair.json');history=set()
    demand(meta['labels']==family['labels']+repairs['labels']+(meta.get('offset') or []) and family['base']==meta['previous'],'plan lineage')
    for name in family['labels']+repairs['labels']+['early-work'+str(i) for i in range(7)]+['late-work0','late-work1']:
        demand(name not in allsets,'repeated label');allsets.add(name)
        folder=E/name
        plan=read51(folder/'plan.json');summary=read51(folder/'summary.json')
        demand(plan['profile']==profile.hex() and summary['complete'] and len(plan['tasks'])==len(set(plan['tasks'])),'plan')
        roll=Counter();family_batch=name.startswith('family-')
        for h in plan['tasks']:
            doc=json.loads(gzip.decompress((folder/(h+'.json.gz')).read_bytes()))
            demand(doc['profile']==profile.hex() and doc['path']==h,'path')
            q=bytes.fromhex(h);k=key(q)
            demand(all(q[j] in r8[key(q[:j])] for j in range(3,len(q),2)),'ancestor ranking')
            roll.update(tasks=1,queries=doc['counts'].get('black',0),certificates=len(doc['proofs']),solved=int(doc['closed']))
            if family_batch:
                demand(k not in initial,'same board twice');initial.add(k)
                a=key(q[:-1]);rank=r8[a].index(q[-1]);demand(earlier.get(a,-1)<rank,'weak sibling ahead of strong');earlier[a]=rank
            if doc['closed']:
                demand(len(doc['proofs'])==1 and doc['proofs'][0]['graph']['path']==list(q),'incorrect evidence')
                if family_batch or name=='joins':
                    demand(k not in done,'duplicate closure');done.add(k)
            if doc['counts'].get('before_engine'):
                demand(doc['closed'] and not doc['counts'].get('black'),'miscredited transfer')
                guided[name.split('-')[0]]+=1
            if doc['counts'].get('won_strong'):
                ws=r8[key(q[:-1])];demand(ws.index(doc['counts']['donor'])<ws.index(q[-1]),'strong rank')
            for x in doc['proofs']:
                p=check(x)
                demand(p.startswith(q),'task position')
                roll['nodes']+=x['nodes']
        demand(+roll==Counter(summary['stats']),'batch totals')
    eligible={key51(h) for h in read50('release3/frontier.json')['paths'] if len(h)>=24}
    newly=set()
    if meta.get('offset'):
        from maps51 import mapped
        newly=mapped(meta,r8,profile,check)
    demand(initial==eligible and done<=initial and done|newly==set(map(key51,meta['closed'])),'unbacked delta')
    proven={}
    for name in meta['stage']:
        f=E/name;ix=read51(f/'index.json');blob=(f/'proved.json.gz').read_bytes()
        demand(ix['profile']==profile.hex() and hashlib.sha256(blob).hexdigest()==ix['hash'],'early hash')
        rows=json.loads(gzip.decompress(blob));demand(len(rows)==len(ix['proofs']),'claim size')
        for x in rows:
            p=check(x);demand(ix['proofs'][group(p)]==x['digest'],'stage binding')
            if len(p)==4:proven[p.hex()]=x['digest']
    demand(set(proven)==set(meta['attached']) and all(rootproof[k]==v for k,v in proven.items()),'missing white4')
    print('v51 provenance',len(allsets),'batches',len(initial),'selected',len(done),'confirmed',dict(guided),'directly guided',flush=True)
