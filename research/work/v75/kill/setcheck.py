"""Optional pure Python audit. Uses the independent set-based recursive referee."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'math_proof'))
from reference import judge, completions, bits, OK, FIVE, ALL, FIVE_AT

VERSION = 'renju-h8-square3_line4-35-full-white-pass-v75'


def need(value, why):
    if not value:
        raise ValueError(why)


def zone(m):
    for k in range(225):
        x, y = abs(k%15-m%15), abs(k//15-m//15)
        if max(x,y) <= 3 or max(x,y) == 4 and min(x,y) in (0,4):
            yield k


ZONES = [sum(1 << k for k in zone(m)) for m in range(225)]


def check(p, token, limit=19, locked=-1):
    need(type(p)==bytes and 2<=len(p)<=34 and not len(p)%2 and p[0]==112 and
         len(set(p))==len(p) and max(p)<225, 'bad prefix')
    need(type(limit)==int and 1<=limit<=19 and type(locked)==int and -1<=locked<225,'bad settings')
    body = {k:v for k,v in token.items() if k!='sha256'}
    need(set(body)=={'format','p','b','d','nodes'} and body['format']==VERSION and body['p']==p.hex(),'bad format')
    need(hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':')).encode()).hexdigest()==token.get('sha256'),'hash')
    B=W=0
    for i,m in enumerate(p):
        move=1<<m
        if i%2:
            W|=move
            need(not any(W&mask==mask for mask,_ in FIVE_AT[m]),'prior White win')
        else:
            need((not i or ZONES[m]&(B|W)) and judge(B,W,m)[0]==OK,'bad prefix Black')
            B|=move
    rows=token['nodes']
    need(type(rows)==list and rows and all(type(body[k])==int for k in ('b','d')),'bad root')
    need(rows[-1][:2]==[body['b'],body['d']] and locked in (-1,body['b']),'wrong first move')
    seen=set()
    counts=Counter()
    def visit(B,W,k,h):
        row=rows[k];seen.add(k)
        need(type(row)==list and len(row)>=3 and all(type(i)==int for i in row),'bad row')
        x,d,f,*rest=row
        need(0<=x<225 and 1<=d<=h and d%2 and ZONES[x]&(B|W),'bad Black move or horizon')
        result=judge(B,W,x)[0]
        counts['nodes']+=1
        if result==FIVE:
            need(f==-2 and d==1 and not rest,'false terminal')
            return d
        B|=1<<x
        need(result==OK and not completions(W,B,black=False),'Black foul or White win')
        ends=completions(B,W)
        choices=ALL&~(B|W)
        counts['white']+=choices.bit_count()+1
        counts['passes']+=1
        if ends.bit_count()>=2:
            need(f==-1 and d==3 and not rest,'bad two-end proof')
        elif ends:
            need(f==ends.bit_length()-1 and len(rest)==1 and 0<=rest[0]<k,'uncovered forced reply')
            need(d==2+visit(B,W|ends,rest[0],d-2),'forced distance')
        else:
            need(f==-3 and len(rest)%2 and 0<=rest[0]<k,'missing quiet branch')
            keys=rest[1::2]
            need(keys==sorted(set(keys)) and all(0<=w<225 and choices>>w&1 for w in keys),'bad exceptions')
            override=dict(zip(keys,rest[2::2]))
            need(all(0<=i<k and i!=rest[0] for i in override.values()),'bad child')
            worst=visit(B,W,rest[0],d-2)
            for w in bits(choices):
                worst=max(worst,visit(B,W|(1<<w),override.get(w,rest[0]),d-2))
            need(d==2+worst,'wrong quiet distance')
        return d
    height=visit(B,W,len(rows)-1,min(limit,35-len(p)))
    need(len(seen)==len(rows),'unreachable template')
    return dict(counts,b=body['b'],d=height)

if __name__=='__main__':
    docs=json.loads((Path(__file__).parent/'proofs.json').read_bytes())
    for token in docs:
        print(check(bytes.fromhex(token['p']),token))
