"""Recompute paired results and require a replayable witness for each reported success."""
from release50 import *
sys.path.insert(0,str(W/'src'))
from transfer50 import D4,REV,Library
def unit_tests():
    demand(len(set(D4))==8 and all(t[112]==112 and t.translate(D4[REV[i]])==bytes(range(256)) for i,t in enumerate(D4)),'D4 group')
    a=bytes([112,110,98,66,70,125,73,105]);b=25
    for i in range(1,8):
        lib=Library({(a[:2].hex(),B.raw(a)):('t',b)})
        q=a.translate(D4[i])
        demand(any(h[0]=='sym' and h[2]==D4[i][b] for h in lib.proposals(q,[])),'missing symmetry')
    lib=Library({(a[:2].hex(),B.raw(a)):('t',b)})
    p=a[:-1]+b'\x08'
    demand(lib.proposals(p,[105,8])[0][:4]==('strong',0,b,105),'strong sibling')
    demand(lib.proposals(p,[8,105])[0][0]=='near','reverse rank')
    demand(not lib.proposals(a[:-1]+bytes([b]),[]),'occupied transfer')
    demand(not lib.proposals(a[:-3]+bytes([12,73,16]),[]),'two White changes')
    demand(not lib.proposals(a[:-2]+bytes([74,105]),[]),'Black mismatch')
def evidence(r8,profile,kp,baseline,V,ref,pins):
    unit_tests()
    history=set();results={};witnesses=set()
    def load(label):
        if label in results:return results[label]
        plan=read50(label+'/plan.json');summary=read50(label+'/summary.json');counts=Counter();rows={}
        demand(plan['profile']==profile.hex() and summary['complete'] and len(plan['tasks'])==len(set(plan['tasks'])),'batch')
        for h in plan['tasks']:
            doc=json.loads(gzip.decompress((W/label/(h+'.json.gz')).read_bytes()))
            p=bytes.fromhex(h)
            demand(doc['profile']==profile.hex() and doc['path']==h and key(p) in baseline,'scope')
            demand(all(p[j] in r8[key(p[:j])] for j in range(3,len(p),2)),'historical rank')
            counts.update(tasks=1,solved=int(doc['closed']),queries=doc['counts'].get('black',0),certificates=len(doc['proofs']))
            if doc['closed']:
                demand(len(doc['proofs'])==1 and doc['proofs'][0]['graph']['path']==list(p),'closed root')
                history.add(key(p))
            for row in doc['proofs']:
                g=row['graph'];q=bytes(g['path']);r=ranks(g)
                demand(q.startswith(p) and all(r8[q[:2].hex(),k]==v for k,v in r.items()),'ranked donor')
                demand(row['nodes']==len(g['nodes']) and validate8(g,r,profile,35).hex()==row['digest'],'batch claim')
                counts['nodes']+=row['nodes']
                if V:demand(V.verify_phase(ref,g,q,8,r,pins,max_ply=35)==row['nodes'],'replay')
                seen=set()
                def walk(q,j):
                    if j in seen:return
                    seen.add(j);witnesses.add(key(q))
                    z=g['nodes'][j]
                    for w,c in z.get('white',{}).items():walk(q+bytes([z['black'],int(w)]),c)
                walk(q,0)
            if doc['counts'].get('won_strong'):
                ws=r8[key(p[:-1])]
                demand(doc['closed'] and ws.index(doc['counts']['donor'])<ws.index(p[-1]),'sibling order')
            rows[h]=doc
        demand(+counts==Counter(summary['stats']),'batch totals')
        results[label]=rows
        return rows
    paired=read50('compare.json')
    for i,letter in enumerate('ab'):
        a,b=('base-'+letter,'guided-'+letter)
        spec=read50(a+'/plan.json')
        demand(spec==read50(b+'/plan.json') and spec['tasks']==paired['parts'][i],'unpaired budgets')
        load(a);load(b)
    examples=read50('examples.json')
    guided={k:x for letter in 'ab' for k,x in results['guided-'+letter].items() if x['counts'].get('before_engine')}
    demand(examples['profile']==profile.hex() and len(examples['records'])==len(guided)==32,'examples count')
    for z in examples['records']:
        doc=guided.pop(z['path']);q=bytes.fromhex(z['path']);s=z['sym'];back=D4[REV[s]]
        a={back[b] for b in z['from_black']};b={back[w] for w in z['from_white']};w=set(q[1::2])
        demand(a==set(q[::2]) and len(a)==len(b)==len(q)//2 and not a&b,'transferred position')
        demand(z['white']==r8[key(q[:-1])] and back[z['move']]==z['target'] and z['target'] not in q,'candidate')
        if z['kind']=='sym':
            demand(s!=0 and b==w and z['donor']==-1,'not an exact symmetry')
        else:
            demand(len(w-b)==1 and b-w=={z['donor']},'bad White replacement')
            if z['kind']=='strong':demand(w-b=={q[-1]} and z['white'].index(z['donor'])<z['white'].index(q[-1]),'reversed ranks')
        if z['from_order']:
            raw=(bytes(sorted(z['from_black']+[z['move']]))+b'\xff'+bytes(sorted(z['from_white']))).hex()
            demand(any(r8.get((bytes([112,i]).hex(),raw))==z['from_order'] for i in z['from_white']),'reference order')
        row,=doc['proofs'];root=row['graph']['nodes'][0]
        move=root['black'] if 'black' in root else root['vcf'][0]
        demand(doc['counts'].get('won_'+z['kind']) and move==z['target'] and root.get('order',[])==z['to_order'] and row['nodes']==z['nodes'] and row['digest']==z['digest'],'wrong target')
    demand(not guided,'omitted examples')
    prior={};cnt=Counter()
    waves=read50('waves.json')
    for i,tier in enumerate(waves['waves']):
        for h in tier:
            q=bytes.fromhex(h);k=key(q[:-1]);r=r8[k].index(q[-1])
            demand(k not in prior or prior[k][0]<i and prior[k][1]<r,'weak sibling dispatched first')
            prior[k]=(i,r)
        rows=load('relay-'+str(i))
        demand(set(rows)<=set(tier) and all(key(bytes.fromhex(t)) in witnesses for t in set(tier)-set(rows)),'unexplained skips')
        for x in rows.values():cnt.update(x['counts'])
    cnt.pop('donor',None)
    demand(dict(cnt)==read50('wave-progress.json')['counts'],'result counts')
    pairs=read50('pairs.json')['pairs']
    for x,y in pairs:
        a=bytes.fromhex(x);b=bytes.fromhex(y);ws=r8[key(a[:-1])]
        demand(key(a[:-1])==key(b[:-1]) and ws.index(a[-1])<ws.index(b[-1]),'crossed parent')
    for i in range(2):
        for j in range(2):
            a='order-s%d-%d'%(i,j);b='order-w%d-%d'%(i,1-j)
            demand(read50(a+'/plan.json')==read50(b+'/plan.json') and list(load(a))==list(load(b))==[v[j] for v in pairs[i::2]],'crossed plans')
    demand(list(load('regular'))==read50('rescue.json')['remaining'][:read50('rescue.json')['selected']],'fallback queue')
    demand(not history&kp and baseline-kp==baseline&witnesses,'unexplained frontier removal')
    print('paired data',len(results),'batches',len(history),'direct',len(baseline-kp),'including internal boards',flush=True)
if __name__=='__main__':unit_tests();print('D4 and proposal checks passed')
