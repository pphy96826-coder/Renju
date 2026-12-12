"""Independently verify two seven-ply refutations. No C libraries or engine."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from functools import lru_cache
import json
from reference import judge,ALL,FIVE_AT,LINES,OK,FIVE,LONG,FOURS,THREES,bits,single
COLUMNS='ABCDEFGHIJKLMNO'
LABELS=[COLUMNS[i%15]+str(15-i//15) for i in range(225)]
NUM={label:i for i,label in enumerate(LABELS)}
FILES=Path(__file__).resolve().parent.parent/'sourceproof73'
CASES=[
('proof.json','1d0de197e95cc9e63764c6088ef3fdd914afe422aaafc3f8801453254af29f09',22),
('cap/proof.json','90407222949b5831cda5cc5f8fc2b74a773523d3d52d9301edb8efb2f44adefa',28)]
ZONE=[]
for p in range(225):
    zone=0
    for t in range(225):
        dx=abs(t%15-p%15);dy=abs(t//15-p//15)
        if max(dx,dy)<=3 or max(dx,dy)==4 and min(dx,dy) in (0,4):zone|=1<<t
    ZONE.append(zone)
def need(v,msg):
    if not v:raise ValueError(msg)
def unique(keys):
    d=dict(keys);need(len(d)==len(keys),'duplicate key');return d
def white(W,x):return any(W&seg==seg for seg,_ in FIVE_AT[x])
@lru_cache(maxsize=30000)
def possible(B):
    return sum_unique(s&~B for s,e in LINES if not e&B and single(s&~B))
def sum_unique(values):
    m=0
    for v in values:m|=v
    return m
def run(path,digest,n):
    raw=(FILES/path).read_bytes()
    need(sha256(raw).hexdigest()==digest,'wrong proof')
    doc=json.loads(raw,object_pairs_hook=unique)
    h=doc['history']
    need(len(h)==n and h[0]=='H8' and doc['plies']==7 and n+7<=35,'context')
    counts=Counter();B=W=0
    for i,label in enumerate(h):
        p=NUM[label];v=1<<p
        need(not (B|W)&v,'occupied prefix')
        if i and not ZONE[p]&(B|W):counts['prefix_outside']+=1
        if i%2:
            W|=v;need(not white(W,p),'White won')
        else:
            need(judge(B,W,p)[0]==OK,'Black prefix');B|=v
    if n==28:need(not counts['prefix_outside'],'history outside')
    def visit(B,W,node,level):
        responses={}
        for w,ms in node['by_white'].items():
            need(ms and w in NUM,'White key')
            for m in ms:
                need(m not in responses,'duplicate Black move')
                responses[m]=w
        fouls=node['fouls'];free={LABELS[i] for i in bits(ALL&~(B|W))}
        need(not set(fouls)&set(responses) and set(fouls)|set(responses)==free,'partition')
        if level==1:need(set(node['next'])==set(responses),'subtrees')
        for label in sorted(free):
            x=NUM[label];r=judge(B,W,x)[0]
            need(r!=FIVE,'Black wins immediately')
            if r!=OK:
                reason={FOURS:'四四',THREES:'三三',LONG:'长连'}[r]
                need(fouls.get(label)==reason,'foul mismatch '+label+' '+reason)
                counts[reason]+=1;continue
            need(label in responses,'false foul '+label)
            counts['legal']+=1
            y=NUM[responses[label]]
            B2=B|(1<<x);W2=W|(1<<y)
            need(not (B2|W)&(1<<y) and ZONE[y]&(B2|W),'invalid White response')
            if white(W2,y):
                counts['white_won']+=1;continue
            if level==0:
                need(label=='E7' and responses[label]=='I4','unbound branch')
                visit(B2,W2,doc['black'+str(n+3)],1)
            elif level==1:visit(B2,W2,node['next'][label],2)
            else:
                need(not possible(B2)&~W2,'Black can win in seven plies')
                counts['leaves']+=1;counts['excluded']+=225-n-6
    visit(B,W,doc['black'+str(n+1)],0)
    print(path,dict(sorted(counts.items())),flush=True)
if __name__=='__main__':
    for case in CASES:run(*case)
