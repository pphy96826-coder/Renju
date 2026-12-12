"""Replay the rank breakdown and match a migrated subtree against the issued graph."""
import gzip, json
from pathlib import Path
from collections import Counter
from verify51 import demand, ranks, validate8
D=Path(__file__).resolve().parent
B=D/'bench60'
def read(p):
    with (gzip.open if p.suffix=='.gz' else open)(p,'rb') as f:return json.load(f)
def positions(i):
    rows=read(D/f'v{i}/result/next.json')['groups']
    holes={p:j+1 for row in rows for p,j in zip(row['paths'],row['indices'])}
    demand(set(holes)==set(read(D/f'v{i}/result/frontier.json')['paths']),'ranking coverage')
    return holes
def same_tree(s,t):
    a,b=s['graph'],t['graph']
    p,q=b['path'],a['path']
    demand(q[:len(p)]==p and (len(q)-len(p))==8,'ancestor')
    j=0
    for k in range(len(p),len(q),2):
        z=b['nodes'][j]
        demand(z['black']==q[k] and q[k+1] in z['order'],'wrong branch')
        j=z['white'][str(q[k+1])]
    seen={}
    def verify(i,u):
        if i in seen:
            demand(seen[i]==u,'changed transposition')
            return
        seen[i]=u
        x,y=a['nodes'][i],b['nodes'][u]
        demand({k:v for k,v in x.items() if k!='white'}=={k:v for k,v in y.items() if k!='white'},'changed attack or reply')
        demand(set(x.get('white',{}))==set(y.get('white',{})),'reply coverage')
        for w,r in x.get('white',{}).items():verify(r,y['white'][w])
    verify(0,j)
    demand(len(set(seen.values()))==len(seen)==len(a['nodes'])==25,'retained graph')
    return j
def replay():
    first,mid,now=map(positions,[59,60,61])
    demand(now.items()<mid.items()<first.items(),'changed frontier')
    spec=read(B/'sample.json');profile=bytes.fromhex(spec['profile'])
    roll={i:Counter() for i in range(5,9)}
    trials={};unique=set()
    for j,part in enumerate(spec['parts']):
        for row in part:
            p=row['p'];i=row['rank']
            demand(p not in trials and i==first[p],'target')
            c=roll[i]
            x=read(B/f'trial-{3*j}'/(p+'.json.gz'))
            y=read(B/f'trial-{1+j}'/(p+'.json.gz'))
            trials[p]=(row,x)
            demand(x['path']==y['path']==p and not x['closed'],'pair')
            unique.update(a['digest'] for a in x['proofs'])
            c.update(targets=1,available=int(bool(row['sources'])),sources=len(row['sources']),
                     partial=int(bool(x['proofs'])),proofs=len(x['proofs']),baseline=int(y['closed']),
                     removed=int(p not in now),pending=int(p in now))
    demand(set(trials)=={h for h,i in first.items() if i>4} and len(unique)==91,'population')
    for i,c in roll.items():print(i,dict(c))
    print('total',dict(sum(roll.values(),Counter())))
    h='70607e627d716e5f616f8f5d'
    demand(set(mid)-set(now)=={h} and first[h]==8,'single delta')
    joint=read(D/'v61/joint.json')
    row,x=trials[h]
    src,=[z for z in x['proofs'] if z['digest']==joint['source']]
    claim,=read(D/'v61/joint-issued'/(h+'.json.gz'))['proofs']
    demand(claim==read(B/'top-3.json')['closed'][h]['proof'] and joint['digest']==claim['digest'],'join')
    demand([u['rank'] for u in row['sources'] if u['black']==157]==[1,3,4],'recommendations')
    for a,n in ((src,25),(claim,2620)):
        g=a['graph']
        demand(len(g['nodes'])==a['nodes']==n and validate8(g,ranks(g),profile,35).hex()==a['digest'],'graph integrity')
    demand(bytes(claim['graph']['path']).hex()==h and claim['graph']['nodes'][0]['black']==157,'claim identity')
    print('D9 retained',src['nodes'],'nodes at index',same_tree(src,claim),'of',claim['nodes'])
    print('ranks',sorted(Counter(now.values()).items()),'ply',sorted(Counter(len(p)//2 for p in now).items()))
if __name__=='__main__':replay()
