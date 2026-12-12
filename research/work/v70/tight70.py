"""Shorten duplicate VCF leaves in already sealed graphs; never touch the input."""
from live70 import *

P12=bytes.fromhex('704080327e24163f7f4e5c7d')
ORIGINAL='efc255487d8086223e12a91e3ad55d5ce7060270f9cf129dbb09bd8ed9bec43c'
SHORT='047c57582d72acf4e72778b3575e5cf27092aea1130836833a26379f38795af2'

def scan70(g):
    seen={}
    def visit(p,i):
        if i in seen:
            require(seen[i]==rt(p),'invalid transposition')
            return
        seen[i]=rt(p);node=g['nodes'][i]
        yield p,node
        if 'white' in node:
            for w in node['order']:
                yield from visit(p+bytes([node['black'],w]),node['white'][str(w)])
    yield from visit(bytes(g['path']),0)
    require(len(seen)==len(g['nodes']),'unreachable node')

def tighten():
    t=time.monotonic();f=base70();safe70()
    src=D70/'full';dest=D70/'tight'
    (dest/'claims').mkdir(parents=True,exist_ok=True)
    doc=read(src/'verified.json')
    require(doc['base']==HASH67 and doc['profile']==ident8() and doc['claims']['7040']==ORIGINAL and
            doc['coverage']==64 and not doc['pending'] and sha((src/'ranks.json').read_bytes()).hex()==doc['ranks'],'wrong root')
    branch=json.loads(gzip.decompress((D70/'branch'/(P12.hex()+'.json.gz')).read_bytes()))
    c,=branch['proofs'];g=c['graph'];z,=branch['short']
    require(bytes(g['path'])==P12 and c['digest']==SHORT==validate8(g,required(V,g),repair8.profile,35).hex()
            and z['d']==9 and z['b']==98 and branch['closed'],'source changed')
    with local70() as u:
        require(u.issue(P12,V.from_json(g))==c,'bad short proof')
    hints={rt(p):v['vcf'] for p,v in scan70(g) if 'vcf' in v}
    changed={};payload={};jobs=[]
    for h,d in doc['claims'].items():
        c=read(src/'claims'/(h+'.json'));g=c['graph'];p=bytes.fromhex(h)
        require(bytes(g['path'])==p and c['digest']==d==validate8(g,required(V,g),repair8.profile,35).hex(),'bad parent')
        swaps=[]
        for q,n in scan70(g):
            line=hints.get(rt(q))
            if line and 'vcf' in n and len(n['vcf'])>len(line):
                swaps.append([q.hex(),n['vcf'],line]);n['vcf']=line
        if swaps:
            require(len(swaps)==5 and h in ('7040','70408032','704080327e24'),'unplanned change')
            changed[h]=dict(previous=d,swaps=swaps)
            jobs.append([(p,V.from_json(g))])
        payload[h]=c
    require(len(changed)==3,'missing replacement')
    print('REPLAY-TIGHT',list(changed),flush=True)
    seal51.book=f.rank;seal51.live=live70
    with mp.get_context('fork').Pool(len(jobs)) as pool:
        for item in pool.imap_unordered(seal51.link_chunk,jobs,chunksize=1):
            c,=item;h=bytes(c['graph']['path']).hex()
            require(c['graph']==payload[h]['graph'] and c['nodes']==doc['nodes'][h],'different graph')
            payload[h]=c
            doc['claims'][h]=c['digest']
            changed[h]['new']=c['digest']
            print('TIGHT',h,c['digest'],flush=True)
    safe70()
    for h,c in payload.items():atomic(dest/'claims'/(h+'.json'),c)
    atomic(dest/'ranks.json',read(src/'ranks.json'))
    require(sha((dest/'ranks.json').read_bytes()).hex()==doc['ranks'],'changed frozen ranks')
    doc['tighten']=dict(previous=ORIGINAL,source=SHORT,changes=changed,seconds=round(time.monotonic()-t,3))
    atomic(dest/'verified.json',doc)
    print('TIGHT-END',doc['claims']['7040'],flush=True)
if __name__=='__main__':tighten()
