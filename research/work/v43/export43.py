"""Consistent online backup, compact machine-readable status, and replayable selected certificates."""
from graph43 import *
import gzip
def export():
    d=Graph();tmp=Y/'snapshot.new';dst=sqlite3.connect(str(tmp))
    try:
        d.db.backup(dst,pages=512,sleep=.05)
        dst.execute('PRAGMA journal_mode=DELETE')
        require(dst.execute('PRAGMA integrity_check').fetchone()==('ok',),'bad snapshot')
        require(not dst.execute('PRAGMA foreign_key_check').fetchone(),'broken edge')
    finally:dst.close();d.close()
    target=Y/'snapshot.sqlite3';tmp.replace(target)
    summary=dict(utc=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime()),profiles={},tasks=[])
    examples=[];r=Referee()
    try:
        for width,cap in [(2,35),(4,35),(4,39)]:
            g=Graph(width,cap,target);c=g.summary();db=g.db
            totals=collections.Counter()
            for inside,outside,hits,missing in db.execute('SELECT inside,outside,hits,missing FROM zone WHERE profile=?',(g.id,)):
                i,o,h,m=map(integer,(inside,outside,hits,missing))
                require(not (h&m or i&o) and (i|o)==(h|m),'bitmap')
                totals.update(covered=h.bit_count(),missing=m.bit_count(),inside=(i&h).bit_count(),outside=(o&h).bit_count(),all_extra=int(not m))
            c['extra']=dict(totals)
            c['queue']=dict(db.execute('SELECT status,count(*) FROM task WHERE profile=? GROUP BY status',(g.id,)))
            c['backlog_status']=dict(db.execute('SELECT status,count(*) FROM backlog WHERE profile=? GROUP BY status',(g.id,)))
            for p,status,h,detail in db.execute('SELECT path,status,result,last FROM task WHERE profile=?',(g.id,)).fetchall():
                event=dict(path=seq(p),width=width,cap=cap,status=status,metrics=json.loads(detail or '{}'))
                if status=='verified':
                    obj=g.unpack(h,p);rank=required(V,obj)
                    n=verify(r,p,obj,width,rank,g.pins,cap)
                    event.update(digest=h.hex(),checked=n,within35=V.graph_within(r,obj,p,35))
                    examples.append(dict(graph=obj,ranks=rank,**event))
                summary['tasks'].append(event)
            summary['profiles'][str(width)+'x'+str(cap)]=c
            db.execute('PRAGMA journal_mode=DELETE')
            g.close()
        atomic(Y/'snapshot.json',summary)
        atomic(Y/'selected-proofs.json',examples)
        print(js(summary['profiles']),len(examples),flush=True)
    finally:r.close()
if __name__=='__main__':export()
