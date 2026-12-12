"""Three-ply horizon. Enumerate all remaining five-windows. Never assign missing ranks.
A legal pass is outside this scope. Negative classifications are not inserted as solver results."""
from schedule44 import *
from region44 import FIVE
def candidates(q):
    B=bits(q[::2]);W=bits(q[1::2]);opts=set()
    for z in FIVE:
        if z&W:continue
        free=z&~B
        if free.bit_count()<=1:return set(range(225))-set(q)
        if free.bit_count()==2:opts.update(points(free))
    return opts
def last(q,r,ranks,pins,cn):
    require(len(q)==32 and len(set(q))==32,'board')
    if V.extends_white_five(q):return 'white_five',None
    fixed=pins.get(board(q));potential=candidates(q)
    if not potential:return 'no_window',None
    openrank=False;choice=False
    for b in sorted(potential):
        if fixed and b!=fixed[0] or not V.in_area(b,q):continue
        a=q+bytes([b])
        replies=check_action(r,q,b)
        cn['actions']+=1
        if replies is None:continue
        if not replies:return 'terminal',('t',b)
        wins=V.fives(a)
        if not wins:continue
        choice=True
        if len(wins)>=2:
            obj=dict(path=list(q),nodes=[dict(vcf=[b])])
            try:verify(r,q,obj,4,ranks,pins,35)
            except ValueError:pass
            else:return 'vcf',('v',(b,))
        order=ranks.get(board(a).hex(),[])[:4]
        if len(wins)==1 and wins[0] in order:
            cn['blocked']+=1;continue
        if len(order)<4:openrank=True;continue
        sub={}
        for w in order:
            p=a+bytes([w])
            if V.extends_white_five(p):break
            pin=pins.get(board(p))
            for end in wins:
                if end==w or pin and pin[0]!=end or not V.in_area(end,p):continue
                if check_action(r,p,end)==[]:
                    sub[w]=('t',end);break
            if w not in sub:break
        if len(sub)==4:return 'ranked',('g',b,tuple(order),sub)
    return ('needs_rank' if openrank else 'defended' if choice else 'no_threat'),None
def scan(h):
    f=D/'frontier6'/(h+'.json')
    base=D/'end-6'/'checkpoint'/'width-v21'/(h+'-progress.json')
    data=read(f);require(sha(base.read_bytes()).hex()==data['source'],'frontier')
    ranks=read(base)['ranks'];r=Referee();g=Graph();cn=collections.Counter();extra=collections.Counter()
    table={};saved=[];early=[]
    try:
        for row in data['sites']:
            a=moves(row['prefix']);q=a+moves(row['missing'][0])
            if len(q)!=32:early.append(row);continue
            require(ok() and q[-1] in ranks[board(a).hex()][:4],'scope')
            kind,t=last(q,r,ranks,g.pins,extra)
            cn[kind]+=1;table[seq(q)]=kind
            if not t:continue
            doc=V.plan_json(q,t)
            hid=g.put(r,q,doc,ranks,'last44')
            saved.append(dict(graph=doc,path=seq(q),digest=hid.hex(),ranks=required(V,doc)))
        require(sum(cn.values())+len(early)==len(data['sites']),'account')
        atomic(D/('horizon-'+h+'.json'),dict(counts=dict(cn),effort=dict(extra),sites=early,paths=table,saved=saved))
        print(h,dict(cn),dict(extra),len(early),flush=True)
    finally:r.close();g.close()
if __name__=='__main__':
    with (D/'last.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        preflight()
        with mp.get_context('fork').Pool(3) as pool:pool.map(scan,ROOTS)
        print('DONE')
