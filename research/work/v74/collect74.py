from root74 import *
import sqlite3
def record(x):
    p=bytes(x['graph']['path']);h=p.hex()
    require(validate8(x['graph'],required(V,x['graph']),bytes.fromhex(ident8()),35).hex()==x['digest'] and x['nodes']==len(x['graph']['nodes']),'new graph')
    dest=D74/'claims'/(h+'.json')
    if not dest.exists():atomic(dest,x)
def ranks74():
    orders={};hashes={}
    for path in sorted((D74/'claims').glob('*.json')):
        c=read(path);g=c['graph'];p=bytes(g['path'])
        hashes[p.hex()]=c['digest']
        require(path.stem==p.hex(),'path')
        seen=set();stack=[(p,0)]
        while stack:
            q,i=stack.pop()
            if i in seen:continue
            seen.add(i)
            d=g['nodes'][i]
            if 'white' not in d:continue
            a=q+bytes([d['black']]);ws=d['order'];k=rt(a)
            require(len(ws)==8 and orders.setdefault(k,(a,ws))[1]==ws,'changed order')
            stack.extend((a+bytes([w]),d['white'][str(w)]) for w in ws)
    with sqlite3.connect(DB74.as_uri()+'?mode=ro',uri=True) as db:
        reg={};prior=Counter()
        for k,(a,ws) in orders.items():
            row=db.execute('SELECT ord,path,method FROM extra WHERE h=? AND a=?',k).fetchone()
            if row:
                require(list(row[0])==ws and rt(row[1])==k,'frozen conflict')
                reg[k]=[row[1].hex(),ws];prior[row[2]]+=1
            else:prior['base']+=1
    atomic(D74/'ranks.json',sorted(reg.values()))
    atomic(D74/'status.json',dict(base=HASH67,profile=ident8(),claims=hashes,orders=len(orders),source=prior,sha=sha((D74/'ranks.json').read_bytes()).hex()))
    print('SIGNED',len(hashes),len(orders),prior,flush=True)
if __name__=='__main__':
    safe70()
    frontier=set(read(DEST/'frontier.json')['paths'])
    for f in (D74/'front').glob('*.json.gz'):
        d=json.loads(gzip.decompress(f.read_bytes()))
        if not d['closed']:continue
        z,=d['proofs']
        require(d['profile']==ident8() and bytes(z['graph']['path']).hex()==d['path'] in frontier,'bad export')
        record(z)
    ranks74()
