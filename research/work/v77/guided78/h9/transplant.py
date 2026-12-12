"""Mirror by local reflection, reconstruct missing physical children, verify from scratch."""
from reflect9 import *
from pv import single
def mkey(p):
    a=list(map(reflect,p[3:]))
    if -1 in a:return
    return start('')+bytes(a)
def transplant(path,nm,override=None,force=None,heal=False,siblings=False):
    db=read(path)
    source=bytes.fromhex(db[0][0])[:len(override) if override else 6]
    target=override or mkey(source)
    print('FROM',seq(source),'TO',seq(target),'size',len(db),flush=True)
    acts={};leaves={}
    for h,t,*_ in db:
        p=bytes.fromhex(h)
        r=mkey(p)
        if r is None:continue
        if t:leaves[colored(r)]=t
        else:acts[colored(r[:-1])]=r[-1]
    if force is not None:acts[colored(target)]=force
    print('input',len(acts),len(leaves))
    compact={};work={};count=Counter();todo={};fallback=load_data(['diags','flower','pairs7','other','intermediate'])
    def descend(q):
        k=colored(q)
        if k in compact or k in work or k in todo:return
        if q in fallback and test(q,fallback[q]):
            compact[k]=fallback[q];count['local']+=1;return
        if k in leaves:
            try:t=rotated(leaves[k],q)
            except ValueError:t=None
            if t and test(q,t):
                compact[k]=t;count['mapped']+=1;return
            count['not-replayable']+=1
            if t and heal:
                from repair import rework
                try:fixed=rework(q,t)
                except ValueError:fixed=None
                if fixed and test(q,fixed):
                    compact[k]=fixed;count['healed']+=1;return
        if k in acts:
            a=q+bytes([acts[k]])
            m=physical(a)
            if m is not None:
                work[k]=a
                for w in bits(m):descend(a+bytes([w]))
                return
        todo[k]=q
    descend(target)
    def leftovers():
        print('STAGE',dict(count),'nwork',len(work),'todo',len(todo),list(map(seq,list(todo.values())[:3])),flush=True)
    leftovers()
    if siblings:
        # The local reflection may miss an entire edge. A neighbouring reply can
        # donate a candidate only after full replay on the actual target prefix.
        for k,q in list(todo.items()):
            w=q[-1]
            trial=(w+1,w-15,w+2,w-30,16,29,194,208,45,135,26,196)
            seen=set()
            for c in trial:
                if not 0<=c<225 or c in q:continue
                other=compact.get(colored(q[:-1]+bytes([c])))
                if other is None or id(other)in seen:continue
                seen.add(id(other))
                if test(q,other):
                    compact[k]=other;count['siblings']+=1;del todo[k];break
                if len(seen)>=4:break
        leftovers()
    dump(BASE/(nm+'-init.json.gz'),[q.hex()for q in todo.values()])
    if todo:
        with mp.get_context('fork').Pool(3)as pool:
            for h,t,c in pool.imap_unordered(single,list(todo.values()),chunksize=2):
                if t:
                    q=bytes.fromhex(h);k=colored(q)
                    compact[k]=t;count['searched']+=1;del todo[k]
    leftovers()
    for k,a in sorted(work.items(),key=lambda z:-len(z[1])):
        sub={w:compact.get(colored(a+bytes([w])))for w in bits(physical(a))}
        if all(sub.values()):
            try:t=combine(a,sub)
            except ValueError:t=None
            if t:compact[k]=t;count['joined']+=1;continue
        print('unresolved',seq(a),len(sub),'miss',seq(w for w,t in sub.items()if not t)[:150],flush=True)
    leftovers()
    if colored(target) in compact:
        t=compact[colored(target)]
        print('assembled',seq(target),len(t),t[-1][:3],flush=True)
        print('verified',check(target.hex(),t));dump(BASE/(nm+'.json.gz'),[[target.hex(),t,0]])
    else:
        out=[];openitems=[];seen=set()
        def add(q):
            k=colored(q)
            if k in seen:return
            seen.add(k)
            if k in compact:out.append([q.hex(),compact[k],0])
            elif k in work:
                for w in bits(physical(work[k])):add(work[k]+bytes([w]))
            else:openitems.append(q.hex())
        add(target)
        dump(BASE/(nm+'-rows.json.gz'),out)
        dump(BASE/(nm+'-work.json.gz'),[a.hex()for a in work.values()])
        dump(BASE/(nm+'-holes.json.gz'),openitems)
        print('residual',len(openitems),len(out))
if __name__=='__main__':
    for who,nm in [('G8','i10'),('J6','k7')]:
        path=OUT/('xg7i7'+who+'.json.gz')
        if path.exists():transplant(path,nm)
