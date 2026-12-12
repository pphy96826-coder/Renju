"""Bounded isolated search on high-impact parents. Main DB opened read-only for backup.
Every persisted candidate is replayed against the private frozen rank. Installation is separate."""
from next47 import *
from graph43 import required
import contextlib
DEST=HOME47/'focus'
def priority(h):
    rows=read(HOME47/('impact-10-'+h+'.json'))['rows']
    old=[]
    for line in (HOME47/'round11.log').read_text().splitlines():
        if line.startswith('{"event":"v44-relay-job"'):
            z=json.loads(line)
            if z['root']==seq(bytes.fromhex(h)):old.append(board(moves(z['path'])))
    return [row for row in rows if row['plies']<=28 and bytes.fromhex(row['key']) not in old and row['count']>1]
def checksave(s,q,t,kind,r,h):
    original=board(q)
    g=V.plan_json(q,t);ranks=required(V,g)
    require(reachable(q,r,s.h) and go(),'unreachable')
    n=verify(r,q,g,4,s.frozen,s.h,35)
    hid=validate(g,ranks,s.graph.id,35).hex()
    info=dict(path=seq(q),board=original.hex(),profile=s.graph.id.hex(),digest=hid,nodes=n,kind=kind,ranks=ranks,graph=g)
    atomic(DEST/h/(hid+'.json'),info)
    return dict(path=seq(q),digest=hid,nodes=n,kind=kind)
def trial47(h):
    dest=DEST/h;dest.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(dir=DEST) as td:
        base=Path(td);db=base/'backup.db'
        with contextlib.closing(sqlite3.connect((Y/'graph.sqlite3').as_uri()+'?mode=ro',uri=True)) as a,contextlib.closing(sqlite3.connect(db)) as b:
            a.backup(b,pages=512)
        old=control.install_copy(base,h)
        live43.Graph=lambda w,c:IndexedGraph(w,c,db)
        s=worker(bytes.fromhex(h),4,320,1100)
        s.trace=base/'trace.json';s.flush_enabled=False;s.test44=True;s.dfpn_secs=0
        r=Referee();events=[];saved=[]
        try:
            require(s.graph.path==db and s.snap.parent==V.RUN and s.cache.parent==N.STATE,'private')
            s.graph.db.execute('CREATE TEMP TABLE prior_ids(id BLOB PRIMARY KEY) WITHOUT ROWID')
            s.graph.db.execute("INSERT INTO prior_ids SELECT id FROM witness WHERE profile=? AND kind='and'",(s.graph.id,))
            s.warm7()
            lim=time.monotonic()+168
            for item in priority(h):
                if len(events)>=3 or time.monotonic()+8>lim or not go():break
                q=moves(item['path']);require(board(q).hex()==item['key'],'position')
                if s.already(q) or any(s.already(q[:i]) for i in range(4,len(q),2)):continue
                require(reachable(q,r,s.h),'bad path')
                secs=min(lim-time.monotonic(),72 if not events else 48)
                s.beats(q,phase='proof-number',force=True)
                print('PROBE',h,seq(q),item['count'],flush=True)
                planner=relay44.Planner44(s,s.graph,secs,580,6)
                t=planner.run(q);added=[]
                if t:
                    saved.append(checksave(s,q,t,'seed',r,h))
                    s.memo[board(q)]=t
                    for edge in item['links']:
                        a=moves(edge['after']);ws=list(map(lambda w:moves(w)[0],edge['order']))
                        require([board(a+bytes([w])).hex() for w in ws]==edge['children'],'wrong edges')
                        if not reachable(a[:-1],r,s.h):continue
                        ans=s.join44(a+bytes([ws[0]]),edge)
                        if ans:
                            sub=s.memo[board(a[:-1])]
                            added.append(checksave(s,a[:-1],sub,'parent',r,h))
                    saved.extend(added)
                events.append(dict(q=seq(q),closed=bool(t),stats=dict(planner.stats),parents=len(added),estimate=item['count']))
                print('RESULT',h,events[-1],flush=True)
            # Recover new positive islands even if the target is still open.
            covered=set()
            rows=s.graph.db.execute("""select w.id,p.sample from witness w join position p on p.id=w.pos
                  where w.profile=? and not exists (select 1 from prior_ids o where o.id=w.id) and w.kind='and' and w.verified=1 order by length(p.sample)""",(s.graph.id,)).fetchall()
            for hid,p in rows:
                if not go() or len(saved)>=60:break
                if board(p) in covered or p[:2].hex()!=h or not reachable(p,r,s.h):continue
                g=s.graph.unpack(hid,p)
                if not all(s.frozen.get(k,[])[:4]==v for k,v in required(V,g).items()):continue
                saved.append(checksave(s,p,V.from_json(g),'island',r,h))
                def collect(q,i):
                    k=board(q)
                    if k in covered:return
                    covered.add(k);x=g['nodes'][i]
                    for w,j in x.get('white',{}).items():collect(q+bytes([x['black'],int(w)]),j)
                collect(p,0)
            require(all(s.frozen.get(k,[])[:len(v)]==v for k,v in old['ranks'].items()),'rank changed')
            atomic(DEST/(h+'.json'),dict(tag=h,events=events,proofs=saved,private=True))
            print('DONE',h,len(saved),flush=True)
        finally:
            r.close();s.exports.clear();s.done()
if __name__=='__main__':
    require(go() and read(HOME47/'smoke11.json')['ok'],'guard')
    DEST.mkdir(exist_ok=False)
    worker=engine();control.CHECKPOINT=END/'checkpoint'
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(trial47,ROOTS)


