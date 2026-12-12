"""Require an alternative to the 31st move once any ranked child has a complete horizon rebuttal."""
from pair62 import *
import horizon62 as hz
from collections import defaultdict,Counter
class Alternate(Focus):
    def tryaction(self,p,b,v):
        if (rt(p),b) in rejected:
            self.counts['withdrawn']+=1;return
        d=super().tryaction(p,b,v)
        if d and d.get('ws') and len(p)==30 and hz.refutes(p,b,d['ws']) is not None:
            self.counts['last_turn']+=1;return
        return d
    def visit(self,p,end,donor,pv,depth):
        if len(p)==32:
            if hz.impossible(p):return
            options=hz.remaining(p)
            if options is not None:
                for b,v in sorted(options,key=lambda z:-len(z[1])):
                    if time.monotonic()>end:return
                    d=self.tryaction(p,b,3)
                    if not d:continue
                    if d.get('terminal'):return ('t',b)
                    if d['miss']:continue
                    kids={w:self.lookup(p+bytes([b,w])) for w in d['ws']}
                    if not all(kids.values()):continue
                    z=('g',b,tuple(d['ws']),kids);self.memo[rt(p)]=z;return z
                return
        return super().visit(p,end,donor,pv,depth)
def run():
    global rejected
    f=init();locked62()
    spec=read(HOME62/'horizon.json')
    require(spec['base']==HASH61 and spec['profile']==ident8(),'input')
    db=HOME62/'alternative.sqlite'
    if not db.exists():copy_db(DB62,db)
    bind62(f,db);warm(f)
    rejected=set();parents={};counts=Counter()
    for row in spec['rows']:
        q=bytes.fromhex(row['path']);p=q[:-2];a=q[:-1]
        require(len(q)==32 and row['cut'] and q[-1] in f.rank[rt(a)][:8],'not required')
        opts=hz.remaining(q)
        require(opts is not None and len(opts)==len(row['actions']),'wrong coverage')
        for (b,ends),doc in zip(opts,row['actions']):
            require(doc['b']==b and doc['wins']==list(ends) and len(ends)==1 and doc['outcome']=='blocked' and ends[0] in doc['order'],'wrong justification')
            t=q+bytes([b]);k=rt(t)
            if k in f.rank:require(f.rank[k][:8]==doc['order'],'order conflict')
            else:
                with sqlite3.connect(db) as client:
                    client.execute('INSERT OR IGNORE INTO extra VALUES(?,?,?,?,?)',(*k,bytes(doc['order']),t,'cutback-replay'))
        rejected.add((rt(p),a[-1]));parents[rt(p)]=p;counts[p.hex()]+=1
    supplements(f)
    require(len(parents)==9 and len(rejected)==9,'cohort changed')
    print('REPLAN',len(rejected),sum(counts.values()),flush=True)
    solve50.Adaptive=Alternate
    path=HOME62/'replan-0'
    if not (path/'summary.json').exists():work(f,str(path),list(parents.values()),{},6,450,5)
    for x in pack(str(path)):
        p=bytes.fromhex(x['path'])
        require(all((rt(p),z['graph']['nodes'][0].get('black')) not in rejected for z in x['proofs'] if bytes(z['graph']['path'])==p),'returned forbidden choice')
    print('END REPLAN',flush=True)
if __name__=='__main__':run()
