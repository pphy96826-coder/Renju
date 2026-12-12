"""Case geometry in board coordinates. Include only demonstrations reachable in the new active tree."""
from verify51 import *
from maps51 import backward,forward
Y=D/'v52'
def load52(s):return json.loads((Y/s).read_bytes())
def current52():return Y/load52('current.json')['release']
def segments(h):
    a,b=bytes.fromhex(h).split(b'\xff')
    return [list(a),list(b)]
def guides(rows,roots):
    def locate(p):
        j=next(r['id'] for r in roots if r['p']==list(p[:2]))
        for i in range(2,len(p),2):
            if j<0 or rows[j][0] not in (0,3):return
            z=rows[j]
            if z[1]!=p[i] or p[i+1] not in z[2]:return
            j=z[3][z[2].index(p[i+1])]
        if j>=0 and rows[j][0]==0:return rows[j][1]
    meta=json.loads((current52()/'delta.json').read_bytes())
    seen=set();cases=[]
    for label in meta['offset']:
        for h in load52(label+'/plan.json')['tasks']:
            x=json.loads(gzip.decompress((Y/label/(h+'.json.gz')).read_bytes()))
            if not x['closed']:continue
            q=bytes.fromhex(h)
            d=x.get('witness') or load52(label+'.json')['hits'][h]['hint']
            if h in seen or locate(q)!=d['move']:continue
            seen.add(h)
            tr=d['transform'];b=d['move'];old=d['original']
            src=segments(d['source'][1]);target=[list(q[::2]),list(q[1::2])]
            ax=[];dst=[]
            for n in d['axes']:
                dx,dy=[(1,0),(0,1),(1,1),(1,-1)][n]
                line=[15*y+col for i in range(-4,5) if 0<=(col:=old%15+i*dx)<15 and 0<=(y:=old//15+i*dy)<15]
                ax.append(line);dst.append([backward(m,tr) for m in line])
            demand(all(u is not None for a in dst for u in a),'ray escaped')
            name={'reflect':'镜像','rotate':'旋转','translate':'平移'}[d['kind']]
            n=x['proofs'][0]['nodes']
            wh=group(q[1:2]);fr=group(bytes.fromhex(d['source'][0])[1:])
            anchor=next((k for k in range(225) if forward(k,tr)==k),None)
            detail='局部'+name
            if name=='旋转' and anchor is not None:
                detail='绕 '+group([anchor])+' '+{1:'逆时针旋转 90°',2:'旋转 180°',3:'顺时针旋转 90°'}[tr[0]]
            text=f'白 2 {fr} 线的黑 {group([old])} {detail}，对应白 2 {wh} 线的黑 {len(q)+1} {group([b])}。两条蓝线上的 {d["contacts"]} 枚棋子颜色和位置都吻合。目标盘的 {n:,} 个节点已独立复验。'
            cases.append(dict(p=list(q),b=b,c=-2,t=wh+' · 白 '+str(len(q))+' '+group(q[-1:])+' · '+name,n=text,ref=src,target=target,lines=dst,orig=ax,old=old,nodes=n,shift=tr,kind=d['kind'],receipt=x['proofs'][0]['digest']))
    cases.sort(key=lambda x:(x['p']!=list(bytes.fromhex('706162546f6e8051')),x['kind']!='rotate',-x['nodes']))
    return cases



def universal():
    doc=load52('universal.json');meta=load52('all.json');blob=(Y/'all-lines.json.gz').read_bytes()
    demand(hashlib.sha256(blob).hexdigest()==meta['hash'],'bad sweep hash')
    rows=json.loads(gzip.decompress(blob));demand(len(rows)==doc['tactical'] and all('vcf' in r['graph']['nodes'][0] for r in rows),'bad tactical count')
    demand(load52('all-hard/plan.json')['tasks']==meta['missing'],'missing list')
    for h in meta['missing']:
        task=json.loads(gzip.decompress((Y/'all-hard'/(h+'.json.gz')).read_bytes()))
        r,=task['proofs'];demand(r['graph']['path']==list(bytes.fromhex(h)) and task['closed'],'hard move')
        rows.append(r)
    return doc,meta,rows

