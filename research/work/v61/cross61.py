"""Probe four unique missing responses and exchange branch proposals at E5."""
from reload61 import *
from patch60 import Focus
from transfer50 import move
import fastdead59 as defense
class Cross(Focus):
    def visit(self,p,end,donor,pv,depth):
        if p in offers and not self.lookup(p):
            b=offers[p]
            if b not in p and V.in_area(b,p):
                self.counts['exchange']+=1
                pv=[b]
        return super().visit(p,end,donor,pv,depth)
def run():
    global offers
    f=resume61();locked61();warm(f)
    db=HOME61/'cross.sqlite'
    if not db.exists():copy_db(DB61,db)
    repair8.STORE=seed50.stitch8.STORE=db;supplements(f)
    doc=read(HOME61/'priorities.json');todo=[]
    require(doc['base']==read(HOME61/'current.json')['sha256'],'stale')
    for row in doc['rows']:
        d=next((o for o in row['options'] if o['donor']),None)
        b=next((o for o in row['options'] if o['baseline']),None)
        if not d or not b or not (len(d['miss'])==1<len(b['miss'])):continue
        a=bytes.fromhex(row['p'])+bytes([d['b']]);v=d['miss'][0]
        require(rt(a) not in f.rank or f.rank[rt(a)][:8]==d['ord'],'ordering')
        todo.append(a+bytes([v]))
    require(len(todo)==4,'targets')
    pair=[q for q in todo if q[-1]==154]
    require(len(pair)==2 and pair[0][:9]==pair[1][:9] and pair[0][10:]==pair[1][10:],'E5 siblings')
    offers={};solve50.Adaptive=Cross
    def trial(name,qs,sec):
        folder=HOME61/name
        if not (folder/'summary.json').exists():work(f,str(folder),qs,{},sec,450,len(qs))
        require([q.hex() for q in qs]==read(folder/'plan.json')['tasks'],'mismatch')
        rows=list(pack(str(folder)))
        supplements(f)
        print('TRIAL',name,[(seq(bytes.fromhex(r['path'])),r['closed'],len(r['proofs']),r['counts'].get('exchange')) for r in rows],flush=True)
        return rows
    first=trial('direct-61',todo,14)
    pending=[];trace=[]
    for x in first:
        q=bytes.fromhex(x['path'])
        if q not in pair:continue
        if not x['closed']:pending.append(q)
        alt=pair[1-pair.index(q)]
        def offer(p,b,origin):
            a=alt+p[len(q):]
            if len(a)==len(set(a)) and b not in a and V.in_area(b,a):
                if a in offers:return
                offers[a]=b;trace.append([p.hex(),a.hex(),b,origin])
        for c in x['proofs']:
            g=c['graph'];p=bytes(g['path']);reg=required(V,g)
            require(c['digest']==validate8(g,reg,repair8.profile,35).hex(),'digest')
            offer(p,move(V.from_json(g)),'cert')
        for d in sorted(x['gaps'],key=lambda g:(len(g['miss']),g['value'])):
            p=bytes.fromhex(d['a']);offer(p[:-1],p[-1],'hint')
    atomic(HOME61/'cross-offers.json',dict(base=doc['base'],rows=trace))
    print('OFFERS',len(offers),flush=True)
    if pending:trial('exchange-61',pending,11)
    print('END AUDIT',flush=True)
if __name__=='__main__':run()
