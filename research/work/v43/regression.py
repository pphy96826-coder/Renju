"""End-to-end tests of positive proof data and of the failure boundaries."""
from jobs import *
import copy,random
def rejects(fn):
    try:fn()
    except (ValueError,KeyError):return True
    raise AssertionError('negative test unexpectedly succeeded')
def search_tests():
    # Same AND board, two different incoming Black edges.
    a=moves('H8 G9 G7 I9 F7');b=moves('H8 G9 F7 I9 G7')
    an=Node(a);c=Node(a+moves('I8'));c.seal(('t',1));an.children={c.p[-1]:c};an.update()
    for q in (a,b):
        parent=Node(q[:-1]);parent.children={q[-1]:an};parent.update()
        require(parent.t[1]==q[-1] and parent.pn==0,'incorrect incoming move')
    rng=random.Random(8765)
    for i in range(180):
        truth={};root=Node(moves('H8 G9'))
        for a in range(1,6):
            for w in range(10,14):truth[(a,w)]=rng.random()<.72
        def expand(n):
            if len(n.p)>2:
                if truth[tuple(n.p[-2:])]:n.seal(('t',66))
                else:n.stop()
                return
            n.children={}
            for a in range(1,6):
                v=Node(n.p+bytes([a]));v.children={w:Node(v.p+bytes([w])) for w in range(10,14)}
                v.update();n.children[a]=v
        threshold(root,INF,INF,expand,lambda:True)
        expected=any(all(truth[(a,w)] for w in range(10,14)) for a in range(1,6))
        require((root.pn==0)==expected and (root.dn==0)!=expected,'threshold failure')
def main():
    search_tests();r=Referee();live=Graph();proofs=0;transfer_hits=[]
    try:
        for cap in (35,39):
            db=Graph(4,cap)
            for p,h in db.db.execute("SELECT path,result FROM task WHERE profile=? AND status='verified'",(db.id,)).fetchall():
                g=db.unpack(h,p);verify(r,p,g,4,required(V,g),db.pins,cap);proofs+=1
            db.close()
        rows=live.db.execute("""SELECT w.id,p.sample FROM witness w JOIN position p ON w.pos=p.id
            WHERE w.profile=? AND w.kind='and' AND w.size=5 AND length(p.sample) between 12 and 28
            ORDER BY length(p.sample) DESC LIMIT 500""",(live.id,)).fetchall()
        require(rows and proofs,'no fixtures')
        with tempfile.TemporaryDirectory(dir=Y) as d:
            path=Path(d)/'test.sqlite';test=Graph(4,35,path);h,p=rows[0]
            g=live.unpack(h,p);rank=required(V,g)
            hid=test.put(r,p,g,rank,'test')
            require(test.put(r,p,g,rank,'duplicate')==hid and test.summary()['witness']==5,'deduplication')
            check=test.unpack(hid,p);verify(r,p,check,4,rank,test.pins,35)
            x=copy.deepcopy(g);x['nodes'][0]['white'].pop(next(iter(x['nodes'][0]['white'])))
            rejects(lambda:test.put(r,p,x,rank,'missing'))
            rejects(lambda:test.put(r,p,g,{k:v[::-1] for k,v in rank.items()},'rank'))
            for width,cap in [(4,39),(4,43),(4,49),(8,35)]:
                other=Graph(width,cap,path)
                require(not other.options(p),'cross-profile lookup')
                rejects(lambda:other.unpack(hid,p));other.close()
            trans=MAPS[3];q=p.translate(trans)
            mapped={board(q+bytes([trans[g['nodes'][0]['black']]])).hex():[trans[w] for w in g['nodes'][0]['order']]}
            t,kind=test.fetch(r,q,mapped)
            require(t and kind=='symmetry','rotation replay')
            claim_id='test';test.db.execute("INSERT INTO task VALUES(?,?,1,'ready','',0,0,NULL,'')",(test.id,p))
            require(claim(test,claim_id,120)==p and not claim(test,'other',120),'double lease')
            test.db.execute("UPDATE task SET expiry=0")
            require(claim(test,'new',120)==p,'reclaim')
            rejects(lambda:finish_task(test,claim_id,p,None,{}))
            test.db.execute('DELETE FROM edge WHERE parent=?',(hid,))
            rejects(lambda:test.unpack(hid,p))
            test.close()
        # Migrate real branching plans, changing the last White move. Source
        # orders are never copied to the target. All four new replies must pass.
        stats=collections.Counter()
        for tag in ROOTS:
            if len(transfer_hits)>=4:break
            with sandbox(bytes.fromhex(tag),35,50) as s:
                for h,p in [z for z in rows if z[1][:2].hex()==tag][:22]:
                    if len(transfer_hits)>=4 or time.monotonic()>s.dead:break
                    g=live.unpack(h,p);t=V.from_json(g)
                    candidates=[m for m in range(225) if m not in p and V.in_area(m,p[:-1])]
                    for w in candidates[:2]:
                        q=p[:-1]+bytes([w])
                        z=migrate(s,q,t,[48],stats)
                        if not z or z[0]!='g':continue
                        dest=V.plan_json(q,z)
                        record=live.put(s.r,q,dest,s.frozen,'cross-reply')
                        verify(r,q,live.unpack(record,q),4,s.frozen,s.h,35)
                        transfer_hits.append(dict(source=seq(p),target=seq(q),nodes=len(dest['nodes']),graph=dest,
                            sha=record.hex(),ranks=required(V,dest)))
                        break
        require(transfer_hits,'no branching replay')
        info=dict(ok=True,threshold_cases=180,transposition=True,rank_rejected=True,omission_rejected=True,
            lease_recovered=True,rotation=True,missing_edge_rejected=True,scope_checks=4,
            task_replays=proofs,cross_reply=transfer_hits,transfer_counts=dict(stats))
        atomic(Y/'regression.json',info)
        print('PASSED',proofs,stats,len(transfer_hits),flush=True)
    finally:r.close();live.close()
if __name__=='__main__':main()
