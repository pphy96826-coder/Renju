"""Prefer a real fork, then verified short wins. Revalidate every merged representative."""
from consolidate80 import *
from collections import defaultdict
from pathlib import Path
import shutil
FINAL=DATA/'attack80'
def one(w):
    stem='H8-'+w+'-I7';root=bytes([112,pt(w),128])
    branches=readfile(OUT/(stem+'.routes.json'))
    f=P/('rush-'+w+'.json.gz')
    if not f.exists():
        for suf in ('.routes.json','.proof.json.gz','.verified.json'):
            shutil.copyfile(OUT/(stem+suf),FINAL/(stem+suf))
        return w,readfile(OUT/'summary.json')['roots'][w],{}
    table={};proof=load(OUT/(stem+'.proof.json.gz'))
    for h,t,tag in proof['proofs']:
        v=bytes.fromhex(h);table[key(v if t else v[:-1])]=(t or v[-1],tag)
    del proof
    stats=Counter()
    for h,t,tag in attack['proofs'].get(w,[]):
        a=bytes.fromhex(h);k=key(a if t else a[:-1])
        if len(k)==4:
            table[k]=t or a[-1],'initiative';stats['black5']+=1
        else:table.setdefault(k,(t or a[-1],tag))
    changed=set()
    for h,t in load(f):
        q=bytes.fromhex(h);k=key(q)
        if k not in table:continue
        c,_=table[k]
        d=t[-1][1]
        if type(c)is list:
            if d>c[-1][1] or (d==c[-1][1] and not (t[-1][2]>=0 and c[-1][2]==-3)):continue
        elif d>3 and wins(mask(q[::2])|1<<c)&~mask(q[1::2]):continue
        if k in changed:continue
        table[k]=(t,'initiative-short');changed.add(k)
    seen=set();rows=[];bounds={}
    def visit(q):
        k=key(q)
        if k in seen:return
        seen.add(k);c,tag=table[k]
        if type(c)is list:
            rows.append([q.hex(),c,tag])
            if tag=='initiative-short':stats['changed']+=1
            if len(q)==6 and q[:4] in gaps:stats['through'+str(c[-1][1])]+=1
            return
        require(guard(q,c),'lock')
        a=q+bytes([c]);rows.append([a.hex(),None,tag])
        A,B=mask(q[::2]),mask(q[1::2])
        if judge(A,B,c)[0]==FIVE:return
        T=A|1<<c;ends=wins(T)&~B
        for v in bits(ALL&~(T|B)):
            p=a+bytes([v]);left=ends&~(1<<v)
            if left:
                b=must(p)
                if b>=0:left&=1<<b
            if not left:visit(p)
    claims=[root+bytes([x])for x in range(225)if x not in root]
    # Real paths only. Recalculate the complete coverage independently below.
    for q in claims:
        visit(q)
        c,tag=table[key(q)]
        r=branches['routes'][name(q[3])]
        r.update(black5=name(c if type(c)is int else c[-1][0]),source=tag)
    del table,seen
    output=FINAL/(stem+'.proof.json.gz')
    tr.write(output,dict(format=tr.PROFILE,roots=[root.hex()],claims=[q.hex()for q in claims],proofs=rows))
    del rows
    res=audit(output,1)
    require(not res['unused']and res['claims']==222 and len(res['depths'])==222 and res['absolute_bound']<=35,'merge failure')
    for r in branches['routes'].values():
        d=res['depths'][r['q']]
        stats['shorter']+=int(d<r['absolute_bound']);stats['longer']+=int(d>r['absolute_bound'])
        r['absolute_bound']=d
    branches.update(decisions=res['decisions'],proof_sha256=res['sha256'])
    tr.write(FINAL/(stem+'.verified.json'),res);tr.write(FINAL/(stem+'.routes.json'),branches)
    print('OK',w,res['absolute_bound'],stats['changed'],stats['shorter'],stats['longer'],flush=True)
    return w,dict(verified=222,pending=0,seconds=res['seconds'],absolute_bound=res['absolute_bound'],decisions=res['decisions']),stats
def run():
    global attack,gaps
    s=readfile(OUT/'summary.json')
    attack=load(P/'draftattack.json.gz');gaps=unresolved(BASE)
    FINAL.mkdir(exist_ok=True);results={};total=Counter()
    with mp.get_context('fork').Pool(27)as pool:
        for w,m,c in pool.imap_unordered(one,s['roots']):
            total.update(c);results[w]=m
    s.update(roots=results,refinement=total)
    require(len(s['roots'])==27,'total')
    tr.write(FINAL/'summary.json',s)
    print('TOTAL',total,flush=True)
if __name__=='__main__':run()
