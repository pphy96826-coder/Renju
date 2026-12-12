from rank_ext79 import *
from publish27 import PUB,sheet
from collections import Counter
D=DATA/'checked79'
def combined():
    extra=[];new={}
    for p in sorted(WORK.glob('parallel-*.json.gz')):
        z=json.loads(gzip.decompress(p.read_bytes()))
        w=z['root']
        receipt=readfile(D/('H8-'+w+'-I7.verified.json'))
        require(receipt['sha256']==z['source_digest']and receipt['claims']==222,'new donor proof')
        u=z['density']
        z['density']=dict(black=u[:225],critical=u[225:450],win=u[450:675],length=u[675:711],ordinary=u[711],edges=u[712])
        extra.append(z);new[w]=z['cases']
    require(len(extra)==3,'new sources')
    roots,plans=rank(extra)
    trials=json.loads(gzip.decompress((DATA/'direct79.json.gz').read_bytes()))
    results=profiles(D)
    cut=profiles(OUT79)
    source_count=Counter()
    full=[];top=[];directs=[];summary=Counter()
    matches=[]
    for w,rr in plans.items():
        orig={(t['src'],t['k']):t for t in trials[w]}
        for r in rr:
            s,k=r['src'],r['k']
            x=tr.INV[k][pt(w)]
            if s in new:
                info=new[s][str(x)]
                points={name(tr.D4[k][pt(s)if int(i)==x else int(i)]):d+4 if d>0 else d for i,d in info.items()}
            else:points=orig[s,k]['points']
            require(set(points)=={name(i)for i in range(225)if i not in (112,pt(w),pt(r['b']))},'scope')
            r['ok']=sum(d>0 for d in points.values())
            r['gain']=sum(d>0 and not results[w][a]['absolute_bound']for a,d in points.items())if r['b']=='I7'else None
            require(r['gain'] in (None,0),'unclaimed transfer detected')
            r['direct']=' '.join(a for a,d in points.items() if d>0)
            if r['b']=='I7':
                for a,d in points.items():
                    if d>0 and cut[w][a]['gaps'] and not results[w][a]['gaps'] and (w,a)not in [(v[0],v[1])for v in matches]:
                        matches.append([w,a,s,TITLE[k],r['sourceW'],r['b'],r['dist'],results[w][a]['absolute_bound']])
        compatible=[r for r in rr if r['b']=='I7']
        for group,code in [(rr,'trade'),(compatible,'keep')]:
            largest=max(r['ok'] for r in group)
            choice=next(r for r in group if 20*r['ok']>=19*largest)
            choice[code]=True
            summary[code]+=choice['ok'];summary[code+'Max']+=largest
            summary[code+'-'+choice['src']]+=1
        far=rr[0];source_count[far['src'],far['k']]+=1
        summary['far']+=far['ok']
        summary['candidates']+=len(rr)
        tested=sum(bool(r['absolute_bound'])for r in results[w].values())
        def values(r):return [r['src'],TITLE[r['k']],r['b'],round(r['dist'],4),r['ok']]
        top.append([w,tested,222-tested]+values(far)+values(next(r for r in rr if r.get('trade')))+values(next(r for r in rr if r.get('keep'))))
        for n,r in enumerate(rr,1):
            full.append([w,n,r['src'],TITLE[r['k']],r['sourceW'],r['b'],r['dist'],r['attack'],r['critical'],r['near'],r['conflict'],r['ok'],r['gain'],'是'if r.get('trade')else '','是'if r.get('keep')else '',r.pop('direct')])
    require(len(matches)==16 and len(full)==2352,'trials')
    head=['白二代表','已复验','待补']+[kind+field for kind in ['距离最远 · ','保留95%直移 · ','保留I7兼顾直移 · ']for field in ['来源','变换','黑三','距离','直移通过数']]
    sheet('Choices-v79.csv',head,top)
    sheet('All-plans-v79.csv',['白二代表','距离排序','来源','变换','原白二映射点','候选黑三','平均距离含成五','成五前距离','关键白防距离','两格内比例','同点比例','直移通过数','现有I7待补可直移数','保留95%直移后最远','保留I7兼顾直移','直移预检通过的白四'],full)
    sheet('Grafted-v79.csv',['白二代表','白四','源白二','变换','原白二映射点','黑三','平均距离','复验最晚手数'],matches)
    sheet('Density-v79.csv',['源白二','原棋盘坐标','成五前黑着','成五点','关键白防'],[[w,name(i),t['black'][i],t['win'][i],t['critical'][i]]for w,t in roots.items()for i in range(225)])
    blob=dict(roots=roots,plans=plans)
    (PUB/'Heat-v79.html').write_text((HERE/'heat79.html').read_text().replace('PAYLOAD',json.dumps(blob,separators=(',',':'))))
    print('farthest',source_count,'summary',summary,'grafts',Counter(x[2] for x in matches))
    print('finish',sum(sum(x['win'])for x in roots.values()),'earlier',sum(sum(x['black'])for x in roots.values()))
    for r in top:print(*r)
    return blob
if __name__=='__main__':combined()
