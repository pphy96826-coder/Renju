"""Only merge disjoint, audited claims. Rebuild shared-node reachability and replay from scratch."""
from check80 import *
from snapshot78 import snapshot
from checklocks import must,guard
from reference import ALL,bits,completions,judge,OK,FIVE
from inherit.compact import wins
import hashlib,os
OUT=DATA/'complete80'
def mask(q):return sum(1<<x for x in q)
def part(w):
    stem='H8-'+w+'-I7'
    root=bytes([112,pt(w),128])
    full={root+bytes([x])for x in range(225)if x not in root}
    f=BASE/(stem+'.proof.json.gz')
    src=[(f,BASE/(stem+'.verified.json'))]
    for tag in tags:
        fn=P/('patch'+tag+'-'+w+'.json.gz')
        if fn.exists():src.append((fn,fn.with_suffix('').with_suffix('.json')))
    table={};claims=set()
    for proof,receipt in src:
        checked=readfile(receipt)
        require(not checked['unused']and hashlib.sha256(proof.read_bytes()).hexdigest()==checked['sha256'],'source checksum')
        volume=load(proof)
        incoming={bytes.fromhex(h) for h in volume['claims']}
        require(not incoming&claims and incoming<=full and {q.hex() for q in incoming}==set(checked['depths']),'claim scope')
        claims.update(incoming)
        for h,t,label in volume['proofs']:
            q=bytes.fromhex(h);k=key(q if t else q[:-1])
            table.setdefault(k,(t or q[-1],label))
        del volume
    require(full==claims,'not complete '+w+' '+str(len(full-claims)))
    rows=[];seen=set();decisions={}
    def visit(q):
        k=key(q)
        if k in seen:return
        seen.add(k)
        c,label=table[k]
        if type(c)is list:
            rows.append([q.hex(),c,label]);return
        require(guard(q,c),'lock')
        a=q+bytes([c]);rows.append([a.hex(),None,label])
        A,B=mask(q[::2]),mask(q[1::2])
        if judge(A,B,c)[0]==FIVE:return
        T=A|1<<c
        ends=wins(T)&~B
        for x in bits(ALL&~(T|B)):
            p=a+bytes([x]);left=ends&~(1<<x)
            if left:
                b=must(p)
                if b>=0:left&=1<<b
            if not left:visit(p)
    for q in sorted(full):
        visit(q)
        t,label=table[key(q)]
        decisions[q]=(t if type(t)is int else t[-1][0],label)
    del table,seen
    output=OUT/(stem+'.proof.json.gz')
    tr.write(output,dict(format=tr.PROFILE,roots=[root.hex()],claims=[q.hex() for q in sorted(full)],proofs=rows))
    n=len(rows);del rows
    res=audit(output,1)
    require(not res['unused']and res['claims']==222 and len(res['depths'])==222 and res['absolute_bound']<=35,'merge failure')
    routes={}
    for q,(b,label)in decisions.items():
        routes[name(q[-1])]=dict(q=q.hex(),black5=name(b),source=label,status='verified',absolute_bound=res['depths'][q.hex()],gap_count=0,gaps=[])
    tr.write(OUT/(stem+'.verified.json'),res)
    tr.write(OUT/(stem+'.routes.json'),dict(scope=222,opening=' '.join(map(name,root)),verified=222,untested=0,unresolved=0,routes=routes,decisions=n,proof_sha256=res['sha256']))
    print('OK',w,len(src),res['absolute_bound'],n,flush=True)
    return w,dict(verified=222,pending=0,seconds=res['seconds'],absolute_bound=res['absolute_bound'],decisions=n)
def watch(pause=True):
    global tags
    todo={q.hex() for q in unresolved(BASE)}
    out={};t0=time.monotonic();group=readfile(BASE/'summary.json')['roots']
    OUT.mkdir(exist_ok=True)
    while True:
        tags=[];ok=set()
        for f in sorted(P.glob('receipt*.json')):
            tag=f.stem[7:];r=readfile(f);h=set(r['claims'])
            require(len(h)==len(r['claims'])==sum(x[1]for x in r['tally']) and not ok&h and h<=todo,'bad patch accounting')
            tags.append(tag);ok.update(h)
        left=Counter(name(bytes.fromhex(h)[1])for h in todo-ok)
        available=[w for w in group if w not in left and w not in out]
        if available:
            with mp.get_context('fork').Pool(min(18,len(available)))as pool:
                out.update(pool.imap_unordered(part,available))
            tr.write(OUT/'progress.json',dict(merged=sorted(out),left=left,verified=len(ok),tags=tags))
            print('merged',len(out),len(ok),left,round(time.monotonic()-t0,1),flush=True)
        if len(out)==27:break
        if not pause:return
        if (P/'end_merge').exists() or time.monotonic()-t0>3600:return
        time.sleep(5)
    require(todo==ok,'not all claims')
    s,_,miss=snapshot();require(not miss,'original incomplete')
    tr.write(OUT/'summary.json',dict(source=s,total=27,reviewed=27,roots=out,closed_roots=27,verified=5994,target=5994,untested=0,unresolved=0,complete=True))
    print('ALL TARGETS',max(r['absolute_bound']for r in out.values()),flush=True)
if __name__=='__main__':watch()
