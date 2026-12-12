"""Batch-check old VCF witnesses against every new White move. No live writes."""
import os, sys, json, time, hashlib, argparse, fcntl, multiprocessing as mp
from pathlib import Path
from collections import Counter, defaultdict
sys.path.insert(0, str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
from source_h8_verify_v5 import ask_many
from source_h8_width_guard_v24 import scoped_room
from stage import Referee, co, board
from focus_v1 import seq

BASE = V.W / 'coverage-v40'
GATE = '86605db65eddfbe245c7a287b8d93323309d67563e99f0758ae8102a873886a8.json.gz'
CAP = 35
def require(ok, msg):
    if not ok: raise ValueError(msg)

def atomic(file, data):
    t = file.with_name(file.name + '.' + str(os.getpid()) + '.tmp')
    t.write_text(json.dumps(data, separators=(',',':'), ensure_ascii=False))
    t.replace(file)

def scope():
    require(V.MAX_FINAL_PLY == CAP and V.spine_active(V.RUN) and
            (V.RUN/'pu-author-main-fixed-v36.enabled').is_file(), 'wrong policy')
    return dict(gate=GATE, max_ply=CAP, rank_policy=V.SPINE_RULE, area='square3_line4',
                pass_move=False, referee=hashlib.sha256(Path('course-proof').read_bytes()).hexdigest(),
                version=40, scope='local VCF suggestions only')

def roots(r):
    m = json.loads((V.RUN/'manifest.json').read_text())
    phase = m['phases']['2']
    require(phase['complete'] and phase['receipt']==GATE,'gate changed')
    gate = V.checked_bytes(V.RUN/GATE)
    require((gate['width'],gate['max_ply'],gate['scope'],gate['root'],gate['orbit_representatives']) ==
            (2,CAP,V.PHASE_SCOPE,[112],[97,96]),'gate scope')
    for w in gate['orbit_representatives']:
        p = bytes([112,w])
        name = gate['receipts'][str(w)]
        require(phase['results'][p.hex()]['receipt']==name, 'root mismatch')
        z = V.checked_bytes(V.RUN/name)
        require((z['width'],z['max_ply'],z['scope'])==(2,CAP,V.PHASE_SCOPE),'root scope')
        n = V.verify_phase(r,z['graph'],p,2,z['ranks'],V.proof_pins(True),max_ply=CAP)
        require(n==len(z['graph']['nodes']), 'unreachable nodes')
        yield p, z

def inventory():
    r = Referee()
    try:
        for p,z in roots(r):
            nodes=z['graph']['nodes']; seen=set(); by={}
            def walk(q,i):
                if i in seen: return
                seen.add(i); node=nodes[i]
                if 'vcf' in node:return
                a=q+bytes([node['black']]); k=board(a)
                order=node['order']
                entry=by.setdefault(k,dict(path=a.hex(),order=order,lines=[]))
                require(entry['order']==order,'different ranks on a transposition')
                for w in order:
                    j=node['white'][str(w)]
                    t=nodes[j].get('vcf')
                    if t and t not in entry['lines']: entry['lines'].append(t)
                    walk(a+bytes([w]),j)
            walk(p,0)
            yield from by.values()
    finally: r.close()

def prefixes(lines):
    unique=dict.fromkeys(tuple(t) for t in lines if t)
    for t in list(unique):
        for j in range(1,len(t)):unique.setdefault(t[:j])
    return list(unique)

def admissible(p,t,fixed):
    if not t or len(p)%2 or len(p)+2*len(t)-1>CAP:return False
    pin=fixed.get(board(p))
    if pin and t[0]!=pin[0]:return False
    for m in t:
        if type(m)!=int or not 0<=m<225 or m in p or not V.in_area(m,p):return False
        p+=bytes([m])
    return True

def init():
    global judge, pins
    judge=Referee(); pins=V.proof_pins(True)
    from multiprocessing.util import Finalize
    Finalize(None,judge.close,exitpriority=10)

def cover(z):
    require(scoped_room(),'disk or STOP')
    a=bytes.fromhex(z['path']);old=z['order']
    ends=V.fives(a)
    forced=len(ends)==1 and ends[0] in old
    lines=z['lines']
    kind='forced' if forced else ('donor' if lines else 'unseeded')
    pool=prefixes(lines)
    if forced and (ends[0],) not in pool:pool.append((ends[0],))
    masks=[0]*len(pool)
    inside=outside=0; requests=[]; stats=Counter()
    for w in range(225):
        if w in a or w in old:continue
        bit=1<<w
        if V.in_area(w,a):inside|=bit
        else:outside|=bit
        p=a+bytes([w])
        candidates=[list(t) for t in pool if admissible(p,t,pins)]
        if candidates:requests.append((p,dict(lines=candidates)))
    for (p,opts),ans in zip(requests,ask_many(judge,requests),strict=True):
        require('error' not in ans, ('referee',seq(p),ans))
        t=ans.get('vcf')
        if not t:continue
        require(t in opts['lines'],'unexpected witness')
        if not V.vcf_within(judge,p,t,CAP):continue
        w=p[-1]; masks[pool.index(tuple(t))]|=1<<w
        label='whole' if t in lines else ('forced_finish' if forced and t==ends else 'prefix')
        stats[label]+=1
    hit=sum(masks); missing=(inside|outside)^hit
    require(hit.bit_count()==sum(stats.values()) and not hit & ~(inside|outside),'mask invariant')
    return dict(**z,kind=kind,inside=hex(inside),outside=hex(outside),missing=hex(missing),
                hits=[[t,hex(m)] for t,m in zip(pool,masks) if m],stats=dict(stats))

def summarize(rows):
    out=defaultdict(Counter)
    for z in rows:
        a=bytes.fromhex(z['path']); k=co(a[1])
        for name in ['all',k,z['kind'],k+'-'+z['kind']]:
            c=out[name];c['positions']+=1
            c.update(z['stats']); gap=int(z['missing'],16)
            c['no_extra_gap']+=int(not gap)
            for side in ('inside','outside'):
                mask=int(z[side],16)
                c[side]+=mask.bit_count();c[side+'_hit']+=(mask&~gap).bit_count()
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--workers',type=int,default=4,choices=range(1,9))
    args=ap.parse_args(); start=time.monotonic()
    require(scoped_room(),'disk or STOP'); BASE.mkdir(exist_ok=True)
    lock=(BASE/'scan.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    ctx=scope(); progress=BASE/'scan.json'
    todo=list(inventory());print('verified both roots;',len(todo),'positions',flush=True)
    done={}
    if progress.is_file():
        old=json.loads(progress.read_text())
        require(old['scope']==ctx,'changed scope')
        done={row['path']:row for row in old['rows']}
    jobs=[z for z in todo if z['path'] not in done]
    def snapshot(final=False):
        rows=[done[z['path']] for z in todo if z['path'] in done]
        summary=summarize(rows)
        data=dict(scope=ctx,complete=final,rows=rows,summary=summary)
        atomic(progress,data)
        print(round(time.monotonic()-start,2),len(rows),summary.get('all'),flush=True)
    if jobs:
        pool=mp.get_context('fork').Pool(args.workers,initializer=init)
        try:
            for row in pool.imap_unordered(cover,jobs,chunksize=2):
                done[row['path']]=row
                if len(done)%64==0:snapshot()
        finally:pool.close();pool.join()
    require(len(done)==len(todo),'partial scan')
    snapshot(True)
if __name__=='__main__':main()

