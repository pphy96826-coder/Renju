"""Positive certificates checked by a set-based Renju referee and five-window geometry.
The three named cases need no compiled code. --outside regenerates transient trees before checking them.
"""
from pathlib import Path
import sys,json,hashlib,collections,multiprocessing
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/'math_proof'),str(ROOT.parent/'v73')]
from refute import ZONE,NUM,unique,white,possible,need
from reference import ALL,FIVE_AT,judge,OK,FIVE,bits
from functools import lru_cache
@lru_cache(maxsize=30000)
def white_gaps(W):
    # Allow overlines for White.
    out=0
    from reference import LINES,single
    for seg,_ in LINES:
        gap=seg&~W
        if single(gap):out|=gap
    return out
def verify(doc,expected):
    p=bytes.fromhex(doc['p'])
    need(p==expected and p[0]==112 and len(p)%2==0 and doc['status']=='WIN','start')
    B=W=0
    for n,v in enumerate(p):
        need(v<225 and not (B|W)&(1<<v),'prefix collision')
        if n%2:
            W|=1<<v;need(not white(W,v),'prefix White win')
        else:
            need(judge(B,W,v)[0]==OK,'prefix Black terminal')
            B|=1<<v
    count=collections.Counter()
    def visit(B,W,z,h):
        m,f,d,kids=z['b'],z['f'],z['d'],z['w']
        need(type(m)==type(f)==type(d)==int and 0<=m<225 and 1<=d<=h and ZONE[m]&(B|W),'Black scope')
        r=judge(B,W,m)[0];count['nodes']+=1
        if r==FIVE:
            need(d==1 and not kids and not z['wins'] and f==-2,'finish')
            return 1
        need(r==OK and d>=3,'bad attack');B|=1<<m
        need(not white_gaps(W)&~B,'immediate White win')
        ends=possible(B)&~W
        need(list(bits(ends))==z['wins'],'ends')
        empty=ALL&~(B|W)
        count['white']+=empty.bit_count()+1
        # If White leaves any endpoint empty, White cannot lengthen a Black
        # run or remove those four stones. Exact five has priority over fouls.
        if ends.bit_count()>=2:
            need(not kids and f==-1 and d==3,'double');return d
        if ends:
            need(f==ends.bit_length()-1,'block');options=[f]
        else:
            need(f==-3,'no endpoint');options=list(bits(empty))+[225]
        need(set(kids)==set(map(str,options)),'incomplete White set')
        worst=max(visit(B,W if w==225 else W|(1<<w),kids[str(w)],h-2) for w in options)
        need(d==2+worst,'distance')
        return d
    d=visit(B,W,doc['proof'],min(10,35-len(p),doc['limit']))
    need(doc['d']==d and doc['b']==doc['proof']['b'],'root mismatch')
    return dict(count,d=d)
def regenerate(item):
    from short70 import reopen
    p,t,expected=item
    q=verify(reopen(p,t),p)
    need(q.get('white',0)==expected and q['d']==t['d'],'receipt')
    return q
def run(full):
    load=lambda p:json.loads(p.read_bytes(),object_pairs_hook=unique)
    result={}
    p=bytes(NUM[m] for m in load(ROOT/'proof.json')['history'])
    result['nine']=verify(load(ROOT/'plus9.json'),p)
    v=ROOT.parent/'v73'
    for i,s in [(12427,'704080327e4e5c1624627f8151728ca6'),(30913,'704080317f5e4f137e7d6204228c018e5219')]:
        result[str(i)]=verify(load(v/f'{i}.json'),bytes.fromhex(s))
    print(result,flush=True)
    if full:
        raw=(ROOT.parent/'math_proof/coverage.json').read_bytes()
        data=load(v/'outside.json')
        need(hashlib.sha256(raw).hexdigest()==data['source']=='1e1a2c16e59682961cf336dd4a854363bc2402fd8d1163f61f9487e51ce9d068','input')
        src=json.loads(raw)['rows'];jobs=[];seen=set()
        for i,w,t,cut,n in data['rows']:
            if not t:continue
            p=bytes.fromhex(src[str(i)]['p'])
            need((i,w) not in seen and all(not ZONE[x]&(1<<w) for x in p),'outside');seen.add((i,w))
            jobs.append((p+bytes([w]),t,n))
        with multiprocessing.get_context('fork').Pool(5) as pool:
            rows=list(pool.imap(regenerate,jobs,chunksize=6))
        result['outside']=dict(verified=len(rows),nodes=sum(r['nodes'] for r in rows),
            white=sum(r.get('white',0) for r in rows),distances=collections.Counter(r['d'] for r in rows))
        need(len(rows)==2803 and result['outside']['white']==182130513,'wrong coverage')
        print(result['outside'],flush=True)
        (ROOT/'positive.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run('--outside' in sys.argv)
