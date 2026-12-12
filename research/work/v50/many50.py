"""Repeat selected-depth engine analysis at the open boundary. Keep each provisional tree separate."""
from batch50 import *
from and50 import Waves
CLS=[('H11','G9'),('H11','G5'),('H11','F13'),('E11','E12'),('G11','H11')]
def chosen(groups):
    sub=read(U/'ranked4.json');rows=read(U/'arms6.json')
    data={x['p']:x['options'] for x in rows}
    result=[]
    for group in groups:
        d=next(x for x in sub if tuple(map(co,bytes.fromhex(x['prefix'])[1:4:2]))==group)
        a=bytes.fromhex(d['prefix']);require(len(d['miss'])==2,'forced pair')
        for w in d['miss']:
            q=a+bytes([w]);require(data[q.hex()],'no candidate')
            result.append((q,data[q.hex()]))
    return result
def stage(f,pairs,labels,name):
    where=U/name;where.mkdir(exist_ok=True)
    if (where/'index.json').exists():
        return read(where/'index.json')
    with tempfile.TemporaryDirectory(dir=U) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=Waves(f,u,labels)
            for p,opts in pairs:
                for x in opts:
                    a=p+bytes([x['b']]);require(x['ws']==f.rank.get(rt(a),[])[:8],'order')
                    w.actions[rt(p)][x['b']]=dict(a=a,v=x['estimate'],ws=x['ws'])
            todo,left=w.frontier([p for p,_ in pairs])
            blob=gzip.compress(js(list(w.issued.values())).encode(),mtime=0)
            (where/'proved.json.gz').write_bytes(blob)
            doc=dict(profile=ident8(),labels=labels,todo=todo,left=left,
                proofs={seq(bytes(x['graph']['path'])):x['digest'] for x in w.issued.values()},hash=sha(blob).hex())
            atomic(where/'index.json',doc)
            print('STAGE',name,len(todo),sum(len(x) for x in todo.values()),left,flush=True)
            return doc
        finally:u.close()
def waves(groups,label,passes,start=0):
    prefer();f=faster();pairs=chosen(groups);labels=[]
    for j in range(start):labels.append(label+'-work'+str(j))
    for j in range(start,passes+1):
        checks();folder=label+'-stage'+str(j)
        doc=stage(f,pairs,labels,folder)
        if not doc['todo'] or j==passes:break
        qlist={}
        for h,qs in sorted(doc['todo'].items(),key=lambda r:len(r[1])):
            for q in sorted(map(bytes.fromhex,qs),key=lambda p:(len(p),p)):
                if len(q)<34:qlist.setdefault(rt(q),q)
        jobs=list(qlist.values())[:180];target=label+'-work'+str(j)
        if not jobs:break
        if j==0:budget,ms=9,1850
        elif j==1:budget,ms=13,2750
        else:budget,ms=11,1900
        if not (U/target/'summary.json').exists():work(f,target,jobs,{},budget,ms,14)
        require(read(U/target/'summary.json')['complete'],'incomplete')
        labels.append(target)
    print('END',label,j,flush=True)
if __name__=='__main__':waves(CLS,'ladder',4)
