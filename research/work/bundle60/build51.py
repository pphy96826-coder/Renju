"""Assemble the exact proof continuations and unresolved edges into a standalone board explorer."""
from verify51 import *
import base64
def build():
    dest=latest()
    def obj(f):return json.loads((dest/f).read_bytes())
    delta=obj('delta.json');gaps=obj('edges.json');report=obj('pressure.json')
    old=read50('release3/pressure.json');covered=set(map(key51,obj('parent-paths.json')))
    pending={key51(h) for h in obj('frontier.json')['paths']}
    missing=set(delta['reused']);certs=[];index={};rows=[];ids={};anchor={}
    def add(x,bound=False):
        g=x['graph'];p=bytes(g['path']);off=len(rows);certs.append([off,x['digest'],group(p)])
        seen=set()
        def walk(q,i):
            if i in seen:return
            seen.add(i)
            z=g['nodes'][i];k=key(q)
            if 'white' in z and k in covered:anchor.setdefault(k,off+i)
            if not i and (bound or k in covered):anchor[k]=off
            if 'white' in z:
                a=q+bytes([z['black']])
                for w,j in z['white'].items():walk(a+bytes([int(w)]),j)
        walk(p,0)
        for z in g['nodes']:
            if 'white' in z:rows.append([0,z['black'],z['order'],[off+z['white'][str(w)] for w in z['order']]])
            elif 'vcf' in z:rows.append([1,z['vcf']])
            else:rows.append([2,z['black']])
    for d in [dest,folder()]+[D/'width8'/v for v in ['fold4','fold3','fold2','fold1','base']]:
        for part in json.loads((d/'index.json').read_bytes())['parts']:
            for x in json.loads(gzip.decompress((d/part['file']).read_bytes())):
                if d==dest or x['digest'] in missing:
                    missing.discard(x['digest']);add(x)
    demand(not missing and set(anchor)==covered,'not all registered positions available')
    for x in json.loads(gzip.decompress((dest/gaps['boundary']['file']).read_bytes())):add(x,True)
    first=len(rows)
    for x in gaps['open']:
        k=key51(x['path']);demand(k not in anchor,'overlap')
        anchor[k]=len(rows);rows.append(None)
    for x in gaps['open']:
        p=bytes.fromhex(x['path']);a=p+bytes([x['b']]);ch=[]
        for w in x['order']:
            q=key(a+bytes([w]));v=anchor.get(q,-1)
            demand((v<0)==(q in pending) and (v>=first or v<0)==(w in x['need']),'gap binding')
            ch.append(v)
        rows[anchor[key(p)]]=[3,x['b'],x['order'],ch]
    roots=[];seen_wait=set()
    for i,r in enumerate(report['rows']):
        q=bytes.fromhex(r['h']);idx=anchor[key(q)];seen=set();tasks={}
        def visit(p,j):
            if j==-1:
                tasks.setdefault(key(p),list(p));return
            if j<first or j in seen:return
            seen.add(j);_,b,ws,links=rows[j]
            for w,child in zip(ws,links):visit(p+bytes([b,w]),child)
        visit(q,idx);seen_wait.update(tasks)
        demand(len(tasks)==r['pending'] and len(seen)==r['blocked'],'root task count')
        roots.append(dict(p=list(q),id=idx,white=r['white'],black=r['black'],was=old['rows'][i]['pending'],pending=r['pending'],one=r['one'],blocked=r['blocked'],paths=list(tasks.values()),details=r['white4']))
    demand(seen_wait==pending,'missing tasks')
    depth={}
    def longest(i):
        if i<0:return 0
        if i not in depth:
            z=rows[i];depth[i]=1+max([longest(j) for j in z[3]] if z[0] in [0,3] else [0])
        return depth[i]
    for r in roots:longest(r['id'])
    for i,z in enumerate(rows):
        if z[0]==0:z.append(max(range(8),key=lambda j:longest(z[3][j])))
    encoded=base64.b64encode(gzip.compress(json.dumps(dict(rows=rows,certs=certs,roots=roots,axis=read51("local-axis.json")["pairs"]),ensure_ascii=False,separators=(',',':')).encode(),compresslevel=5,mtime=0)).decode()
    page=(D/'board51.html.in').read_text().replace('__PAYLOAD__',encoded).replace('__STAMP__',report['utc']).replace('__OPEN__',str(delta['open'])).replace('__TOTAL__',format(delta['missing'],',')).replace('__COUNT__',str(len(delta['all4'])))
    (D/'Tree-v51.html').write_text(page)
    print('standalone board',len(rows),len(certs),len(pending),len(encoded))
if __name__=='__main__':build()
