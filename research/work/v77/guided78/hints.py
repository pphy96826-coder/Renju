"""Combine learned line patterns with votes from D8 copies of related old Black plans."""
from model import *
from math import log1p
from benchmark import dependencies

def profile(q):
    B,W=mask(q[::2]),mask(q[1::2]);moves=area(q)
    pin=PINS.get(colored(q),-1)
    if pin>=0:moves&=1<<pin
    attack=completions(B,W);counter=completions(W,B,False)
    if attack:moves&=attack
    elif counter:moves&=counter if counter.bit_count()==1 else 0
    return B,W,moves

def force(B,W,b):
    R=B|(1<<b)
    return any(not (W&m or R&ends)and (R&m).bit_count()==4 for m,ends in FIVE_AT[b])

def rank(q,scores,k=12):
    B,W,moves=profile(q)
    threats=defaultdict(int)
    for seg,_ in LINES:
        if not B&seg and (W&seg).bit_count()==3:
            a,b=bits(seg&~W)
            threats[a]|=1<<b;threats[b]|=1<<a
    parry=ALL
    for p,m in threats.items():
        if m.bit_count()>=2:parry&=(1<<p)|(m if m.bit_count()==2 else 0)
    first=[];later=[]
    for b in sorted(bits(moves),key=lambda b:-scores[b]):
        kind=judge(B,W,b)[0]
        if kind not in (OK,FIVE):continue
        if kind!=FIVE and not (parry>>b)&1 and not force(B,W,b):later.append(b)
        else:first.append(b)
        if len(first)>=k:break
    return (first+later)[:k]

def voters(targets,exclude):
    # Match B exactly and either all W or all but one. Symmetries only change
    # which examples vote. On the target the model always scores the real board.
    needed=set()
    for q in targets:
        for m in T:
            x=q.translate(m);b=bytes(sorted(x[::2]));w=mask(x[1::2])
            for a in x[1::2]:needed.add((b,w^(1<<a)))
    voters=defaultdict(list)
    for h,b,d,s in read(D/'samples.json.gz'):
        q=bytes.fromhex(h);B=bytes(sorted(q[::2]));W=mask(q[1::2])
        keys=[(B,W^(1<<a))for a in q[1::2]if (B,W^(1<<a))in needed]
        if not keys or (exclude and canon(q)[0]in exclude):continue
        for k in keys:voters[k].append((W,b,s))
    return voters

def votes(q,data):
    raw=Counter();exact=set();seen=set()
    for i,m in enumerate(T):
        x=q.translate(m);B=bytes(sorted(x[::2]));W=mask(x[1::2]);rev=T[INV[i]]
        if (B,W)in seen:continue
        seen.add((B,W))
        for a in x[1::2]:
            for Y,b,s in data.get((B,W^(1<<a)),()):
                j=rev[b]
                if j in q:continue
                if Y==W:exact.add(j);continue
                # Upper choices reflect deliberate long plans. Tactical leaves
                # on a slightly different board make weaker suggestions.
                mult=(0,0.14,2.3,0.20,0.35,0.40,3.0)[s]
                if max(abs(a%15-b%15),abs(a//15-b//15))<=1:mult*=0.65
                raw[j]+=mult
    out={b:min(2.0,0.63*log1p(n))for b,n in raw.items()}
    for b in exact:out[b]=6.
    return out,exact

def build():
    start=time.monotonic()
    model=Model()
    doc=report('s22')
    tips=[bytes.fromhex(h)for h in doc['frontier']]
    parents=[bytes.fromhex(h)[:-1]for h in doc['plan'].values()]
    allboards=list(dict.fromkeys(tips+parents))
    known={bytes.fromhex(h)[:-1]:bytes.fromhex(h)[-1]for h in doc['plan'].values()}
    valid=[(bytes.fromhex(h),b)for h,b in read(D/'held.json.gz')]
    exclude={canon(q)[0]for q,b in valid}
    print('boards',len(tips),len(parents),len(allboards),flush=True)
    data=voters(allboards+[q for q,b in valid],exclude)
    print('voters',len(data),time.monotonic()-start,flush=True)
    info=Counter();stats=Counter();records=[];hints={}
    for i,q in enumerate(allboards):
        logits=model(q);bias,exact=votes(q,data)
        for b,w in bias.items():logits[b]+=w
        new=rank(q,logits)
        key=q.hex();hints[key]=new
        if i<len(tips):
            base=gate(q,10)[:10]
            info.update(eligible=int(len(new)>=2),voted=int(bool(bias)),exact=int(bool(exact)),
                        different_first=int(bool(new and base and new[0]!=base[0])),
                        top1_outside_gate10=int(bool(new and new[0]not in base)),
                        top3_outside_gate10=int(any(b not in base for b in new[:3])))
            records.append(dict(q=seq(q),baseline=seq(base),guided=seq(new),exact=seq(sorted(exact))))
    dump(D/'hints.json.gz',hints);dump(D/'preview.json.gz',records)
    print('tips',info,time.monotonic()-start,flush=True)
    for q,b in valid:
        if must(q)>=0:continue
        B,W,m=profile(q)
        if m.bit_count()<2:continue
        base=gate(q,12)[:12]
        scores=model(q);policy=rank(q,scores);bias,_=votes(q,data)
        for j,v in bias.items():scores[j]+=v
        mixed=rank(q,scores)
        stats['total']+=1
        for tag,row in [('gate',base),('model',policy),('mixed',mixed)]:
            for k in [1,3,6,10,12]:stats[f'{tag}_top{k}']+=int(b in row[:k])
    report0=dict(boards=len(allboards),tips=len(tips),held=stats,diff=info)
    dump(D/'metrics.json',report0)
    print('held out',stats,time.monotonic()-start)
if __name__=='__main__':build()
