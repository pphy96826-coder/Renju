"""Lightweight ordering of tactical probes on pending extra replies only. No ranked search moves change."""
from rollout44 import *
from infer44 import NN
import rollout44,inspect
def validate(db,rows):
    meta=read(D/'inference.json')
    require(meta['profile']==db.id.hex() and sha((D/'predictions.json').read_bytes()).hex()==meta['predictions'],'weights')
    pending={k.hex():p for k,p in db.db.execute("select pos,path from backlog where profile=? and status='ready'",(db.id,))}
    test=[]
    for k,a,hit,m,ex in db.db.execute("""select z.pos,p.sample,z.hits,z.missing,z.exclude from zone z join position p on p.id=z.pos where z.profile=?""",(db.id,)):
        rec=rows.get(k.hex())
        if not rec or not (integer(hit) and integer(m)) or bits(rec['order'])!=integer(ex):continue
        test.append((k,rec,a,integer(hit),integer(m)))
    scores=collections.Counter()
    for k,rec,a,hit,m in test:
        require(len(set(rec['first']))==12 and all((hit|m)>>v&1 for v in rec['first']),'test mask')
        baseline=sorted(points(hit|m),key=lambda x:V.rate(x,a),reverse=True)[:12]
        for model,top in [('ml',rec['first']),('rate',baseline)]:
            for n in (1,4,8,12):
                scores[model+str(n)]+=int(bool(bits(top[:n])&m))
    print('PROSPECTIVE',len(test),dict(scores),flush=True)
    atomic(D/'prospective.json',dict(eligible=len(test),scores=dict(scores),open=len(pending),ids=[i[0].hex() for i in test]))
    return pending
def propose(a,miss):
    rec=predictions.get(sha(board(a)).hex(),{})
    return [x for x in rec.get('first',[]) if miss>>x&1]
original=rescue.rescue
def guided(z):
    missing=int(z['missing'],16)
    if missing.bit_count()<=16:return original(z)
    a=bytes.fromhex(z['path']);picks=propose(a,missing)
    if not picks:return original(z)
    log=collections.Counter(probed=1)
    line=C.judge.ask(a+bytes([picks[0]]),lines=[],search=True).get('vcf')
    if line:
        m=family(a,line,missing,35,C.pins)
        if m:
            log.update(guided_found=m.bit_count())
            z['hits'].append([line,hex(m)])
            z['missing']=hex(missing^m)
    v=original(z)
    v['stats'].update(dict(log))
    totals.update(log)
    return v
def run(slot):
    global totals
    totals=collections.Counter();rescue.rescue=guided
    v=rollout44.process((slot,3,118))
    v.update(totals)
    return v
if __name__=='__main__':
    with (Y/'zones.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(ok() and (D/'rollout-one.json').exists(),'not ready')
        db=Graph();predictions=read(D/'predictions.json')
        try:
            pending=validate(db,predictions)
            todo=[(bytes.fromhex(k),None,p,None,None) for k,p in pending.items() if k not in predictions]
            if todo:
                with NN.np.load(D/'white44.npz',allow_pickle=False) as f:weights=dict(f)
                x,_=NN.batches(todo);score=NN.model(x,weights)
                for (k,_,a,_,_),s in zip(todo,score,strict=True):
                    predictions[k.hex()]=dict(first=[int(w) for w in NN.np.argsort(-s,kind='stable') if w not in a][:16])
        finally:db.close()
        with mp.get_context('fork').Pool(3) as pool:rows=pool.map(run,range(3))
        total=collections.Counter()
        for row in rows:total.update(row)
        atomic(D/'guide.json',dict(total))
        print('DONE',dict(total))
