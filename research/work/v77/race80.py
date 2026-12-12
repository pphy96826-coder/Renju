"""Exact local race check on real Black-7 turns. No evaluation scores."""
from library79 import *
from reference import ALL,LINES,bits,completions,judge,OK,FIVE
from inherit.compact import wins
from fastverify78.run import replay
from checklocks import guard
def mask(xs):return sum(1<<x for x in xs)
def forks(A,B):
    # With exactly three stones, any 4 must use all three.
    opts=defaultdict(set)
    for span,ends in LINES:
        if span&B or A&span!=A:continue
        x,y=bits(span&~A)
        opts[x].add(y);opts[y].add(x)
    return opts
def race(q):
    A,B=mask(q[::2]),mask(q[1::2])
    white=forks(B,A)
    if not white:return None
    kind='open'if any(len(v)>1 for v in white.values())else 'simple'
    checks=[]
    for b in forks(A,B):
        if not guard(q,b)or judge(A,B,b)[0]!=OK:continue
        ends=wins(A|1<<b)&~B
        if ends:checks.append(b)
        if ends.bit_count()>=2:
            replay(q,[[b,3,-1]])
            return kind,'win',name(b)
    return kind,'check' if checks else 'none',','.join(map(name,checks))
def run():
    inputs=unresolved(DATA/'checked79')
    first=Counter();second=Counter();total=Counter();same=Counter();saved=[];roots=set()
    for p,vs in inputs.items():
        for q in vs:
            if len(q)>6:continue
            res=race(q)
            if res:
                total[res[:2]]+=1;first[name(q[4]),*res[:2]]+=1
                roots.add(p)
                cs=[]
                for b in map(pt,['G9','J6','F10','K5']):
                    if b in q[:4] or b==q[5]:continue
                    a=race(p+bytes([b,q[5]]))
                    if a and a[1]=='win':cs.append((name(b),a[2]))
                same[res[0],bool(cs)]+=1
    for w in ['G9','J6','F10','K5','H7','I8']:
        acc=Counter();claims=0;no3=0;covered=0;n=0
        for p in inputs:
            if pt(w)in p:continue
            a=p+bytes([pt(w)])
            good=True;any3=False
            # Enumerate only W6 sharing an empty five-line with both earlier White stones.
            W=mask(p[1::2]);B=mask(a[::2]);c=0
            for span,_ in LINES:
                if span&W==W and not span&B:c|=span&~W
            for x in bits(c):
                q=a+bytes([x]);res=race(q)
                if not res:continue
                acc[res[:2]]+=1
                if res[0]=='open':
                    any3=True
                    if res[1]!='win':good=False
                saved.append([name(p[1]),name(p[3]),w,name(x),*res])
            claims+=1
            if not any3:no3+=1
            elif good:covered+=1
        print(w,claims,covered,no3,acc,flush=True)
    print('actual gaps',len(roots),total,first,same)
    tr.write(DATA/'race80.json',saved)
if __name__=='__main__':run()
