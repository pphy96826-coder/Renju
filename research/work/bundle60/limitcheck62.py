"""Check the last two Black turns against every five-cell segment and the recorded trial rankings."""
from collections import Counter,defaultdict
from replay62 import R,loadall
from verify51 import demand,key
import json
def read(name):return json.loads((R/name).read_bytes())
segments=[]
for x in range(15):
    for y in range(15):
        for dx,dy in ((1,0),(0,1),(1,1),(1,-1)):
            if 0<=x+4*dx<15 and 0<=y+4*dy<15:
                segments.append({(x+i*dx)+15*(y+i*dy) for i in range(5)})
def holes(b,w,n):
    return [line-b for line in segments if not line&w and len(line-b)==n]
def check():
    plan=read('joint.json')
    intended={(h,q) for h,items in plan['todo'].items() for q in items if len(q)==64}
    data=read('horizon.json')
    demand(data['base']==plan['base'] and data['profile']==plan['profile'] and
           {(r['origin'],r['path']) for r in data['rows']}==intended and len(intended)==len(data['rows'])==44,'cohort')
    stats=Counter();trials={};origins=Counter();invalid=set()
    for row in data['rows']:
        p=bytes.fromhex(row['path']);b,w=set(p[::2]),set(p[1::2])
        demand(len(set(p))==32 and max(p)<225 and not holes(b,w,0) and not holes(w,b,0) and not holes(b,w,1),'earlier terminal')
        forced=set().union(*holes(w,b,1))
        possible=defaultdict(set)
        for pair in holes(b,w,2):
            for m in pair:
                if not forced-{m}:possible[m]|=pair-{m}
        actions=row['actions']
        demand(len(actions)==len(possible) and {d['b'] for d in actions}==set(possible) and row['cut'],'incomplete attack set')
        stats['geometry']+=not actions
        for d in actions:
            a=d['b'];order=d['order'];last=possible[a]
            demand(len(order)==len(set(order))==8 and min(order)>=0 and max(order)<225 and not (b|w|{a})&set(order),'illegal reply')
            demand(d['outcome']=='blocked' and sorted(last)==d['wins'] and len(last)==1 and last<=set(order),'unblocked')
            demand(not holes(b|{a},w|last,1),'missed win')
            stats['blocked']+=1;stats['old']+=d['old']
        invalid.add((key(p[:-2]),p[-2]));trials[key(p[:-2])]=p[:-2]
        origins[row['origin']]+=1
    demand(len(trials)==len(invalid)==9 and stats['geometry']==8 and stats['blocked']==160,'counts')
    if (R/'replan-0/summary.json').is_file():
        docs=dict(loadall(R,'replan-0',True))
        demand(set(trials)==set(map(key,docs)) and len(docs)==9,'replans')
        for p,x in docs.items():
            for d in x['gaps']:
                a=bytes.fromhex(d['a'])
                demand((key(a[:-1]),a[-1]) not in invalid,'repeated old choice')
            for c in x['proofs']:
                g=c['graph'];z=g['nodes'][0];move=z['vcf'][0] if 'vcf' in z else z['black']
                demand((key(bytes(g['path'])),move) not in invalid,'old claim')
        stats['solved']=sum(x['closed'] for x in docs.values())
    print('verified',len(segments),'segments',len(intended),'positions',len(invalid),'withdrawn actions',dict(stats),dict(origins))
if __name__=='__main__':check()
