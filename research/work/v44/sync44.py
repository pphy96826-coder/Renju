"""Reconcile asynchronously solved tasks with newly published exact proofs, never stealing leases."""
from schedule44 import *
def sync(h):
    db=Graph();r=Referee();rr=Replay(r,load_table(h));out=[]
    try:
        rows=db.db.execute("""select path,status,last from task where profile=? and substr(path,1,2)=?
          and status in ('ready','open') order by path""",(db.id,bytes.fromhex(h))).fetchall()
        live=read(MAIN/(h+'-progress.json'))
        for q,status,last in rows:
            if not ok():break
            if not db.options(q,1):continue
            ranks=dict(live['ranks'])
            t,_=db.fetch(rr,q,ranks,False,True)
            if not t:continue
            obj=V.plan_json(q,t);prov=required(V,obj)
            current=read(MAIN/(h+'-progress.json'))['ranks']
            extra={k:v for k,v in prov.items() if len(current.get(k,[]))<len(v) and v[:len(current.get(k,[]))]==current.get(k,[])}
            try:hid=db.put(r,q,obj,collections.ChainMap(extra,current),'sync44')
            except ValueError:continue
            row=dict(path=seq(q),digest=hid.hex(),nodes=len(obj['nodes']),rank_extensions=len(extra),verified=True,source='sync44',previous=json.loads(last or '{}'))
            with db.transaction() as conn:
                done=conn.execute("""update task set status='verified',owner='',expiry=0,result=?,last=?
                     where profile=? and path=? and last=? and status=?""",(hid,js(row),db.id,q,last,status))
            if done.rowcount==1:out.append(row)
    finally:r.close();db.close()
    print(h,len(out),flush=True)
    return out
if __name__=='__main__':
    with (D/'sync.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t=time.time_ns()
        with mp.get_context('fork').Pool(2) as pool:rows=sum(pool.map(sync,ROOTS),[])
        atomic(D/('synced-'+str(t)+'.json'),rows);print('DONE',len(rows))
