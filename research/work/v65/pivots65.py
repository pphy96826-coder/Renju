"""Try stronger point searches only at the remaining shared boards, using the verified snapshot of aligned branches."""
from arch65 import *
A=AA+bytes([70,56,96,113])
B=BB+bytes([70,56,83,82])
C=BB+bytes([70,56,99,124])
CRITICAL=[A,B,C,H11+bytes([127]),H11+bytes([124]),BB+bytes([83,82,68,128]),BB+bytes([83,82,68,123])]
def analyze(q):
    with tempfile.TemporaryDirectory(dir=HOME65) as td:
        u=Repair(td);u.reset();u.depth=len(q)
        try:
            rows=measure(u,q,5300,4)
            for r in rows:
                b=r['move'];d=step(u,q,b)
                if not d:continue
                r.update(ws=d['ws'],miss=d['miss'])
                if defense.refutes(q,b,d['ws'])!=None:r['cut']=True
            print('CHOICES',seq(q),[(seq([r['move']]),r['eval'],len(r.get('miss',[]))) for r in rows],flush=True)
            return dict(p=q.hex(),opts=rows)
        finally:u.close()
def run():
    guard65();f=prepare65()
    # Fresh snapshot. The previous isolated work produced partial evidence only.
    path=HOME65/'pivots.sqlite'
    if not path.exists():copy_db(DB65,path)
    attach65(f,path);supplements(f)
    restored=Counter()
    with sqlite3.connect(path) as db:
        for h,ws in read(HOME60/'finish-ranks.json'):
            a=bytes.fromhex(h)
            if a[:2]!=BB[:2] or rt(a) in f.rank:continue
            db.execute('insert or ignore into extra values(?,?,?,?,?)',(*rt(a),bytes(ws),a,'restored60'))
        db.commit()
    db.close();supplements(f)
    with tempfile.TemporaryDirectory(dir=HOME65) as td:
        u=Local8(td);u.counts=Counter()
        try:
            w=collect65(f,u);replay(w)
            prev=plan55.supplements
            try:
                plan55.supplements=lambda obj:require(obj is f,'different')
                for j in range(5):
                    folder=HOME65/('paired'+str(j))
                    if (folder/'summary.json').exists():w.ingest(str(folder))
            finally:plan55.supplements=prev
            w.cache={}
            with mp.get_context('fork').Pool(7) as pool:records=pool.map(analyze,CRITICAL,chunksize=1)
            supplements(f);atomic(HOME65/'proposals.json',records)
            for row in records:
                p=bytes.fromhex(row['p'])
                for o in row['opts']:
                    if 'miss' not in o or o.get('cut'):continue
                    offer(w,p+bytes([o['move']]),o['ws'],o['miss'],score(o))
            for turn in range(3):
                w.cache={};w.filtered.clear()
                ranked=[];trace=[]
                for row in records:
                    p=bytes.fromhex(row['p'])
                    for o in row['opts']:
                        if 'miss' not in o or o.get('cut') or u.lookup(p):continue
                        a=p+bytes([o['move']]);d=lift(w,p,o['move'])
                        if not d:continue
                        value=score(o)
                        if not d['miss']:break
                        qs=[a+bytes([v]) for v in d['miss']]
                        qs=[q for q in qs if not u.lookup(q)]
                        trace.append(dict(a=a.hex(),score=o['eval'],missing=[q.hex() for q in qs]))
                        ranked.append((value>35-len(p),len(qs),value,p,qs))
                # Recover each level from the bottom, testing every White edge again.
                for q in [AA+bytes([70,56,96]),AA+bytes([96,113,70]),BB+bytes([83,82,70]),BB+bytes([70,56,83]),H11,BB+bytes([83,82,68]),BB+bytes([70,56,99])]:
                    lift(w,q[:-1],q[-1])
                for p,b in TARGETS:lift(w,p,b)
                claims={}
                for q in [AA,BB]+CRITICAL:
                    if u.lookup(q):claims[q.hex()]=u.issue(q,u.lookup(q))
                atomic(HOME65/('candidates'+str(turn)+'.json'),dict(claims=claims,trace=trace))
                print('CHECKPOINT',turn,list(claims),flush=True)
                if turn==2 or (u.lookup(AA) and u.lookup(BB)):break
                jobs={}
                def add(q):
                    if len(jobs)>=48 or u.lookup(q) or len(q)>=34 or defense.exclude(q) or w.tried[rt(q)]>turn:return
                    jobs.setdefault(rt(q),q)
                for _,_,_,p,qs in sorted(ranked):
                    if u.lookup(p):continue
                    for q in qs:add(q)
                for _,_,_,p,qs in sorted(ranked):
                    if u.lookup(p):continue
                    for q in qs:
                        for v in w.solve(q):add(v)
                if not jobs:break
                folder=HOME65/('pivot'+str(turn))
                # The parent switch has already run. Do not interrupt sibling attempts for the same trigger.
                for q in jobs.values():redirects.add((rt(q[:8]),q[8]))
                solve50.Adaptive=Rescue
                if not (folder/'summary.json').exists():work(f,str(folder),list(jobs.values()),{},13,1200,10)
                w.ingest(str(folder))
            print('END PIVOTS',flush=True)
        finally:u.close()
if __name__=='__main__':run()
