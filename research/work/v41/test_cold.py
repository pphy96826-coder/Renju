"""Geometry cross-check and paired frozen-end regression against the unchanged dual referee."""
from control import *
from finish import adapt,geometry
import random
def main():
    rng=random.Random(1221)
    counts=collections.Counter()
    answers={}
    ref=V.Referee()
    try:
        for h in ROOTS:
            with tempfile.TemporaryDirectory(dir=X) as d:
                folder=Path(d)
                snap=install_copy(folder,h)
                cls=TX.make_search(V,V.Search,TX.load_index(V))
                p=bytes.fromhex(h)
                s=adapt(V,cls)(p,4,200,800)
                old=cls(p,4,200,800)
                s.trace=folder/'trace.json';old.trace=folder/'base.json'
                s.cautious=old.cautious=False
                sample=[]
                for n in (32,34):
                    paths=[bytes.fromhex(path) for path in snap['paths'] if len(path)==n*2]
                    sample+=rng.sample(paths,40)
                for z in read(T/'extended.json')['rows']:
                    a=bytes.fromhex(z['path'])
                    if len(a)==31 and a.startswith(p) and z['hits']:
                        mask=int(z['hits'][0][1],16)&int(z['inside'],16)
                        if mask:sample.append(a+bytes([(mask&-mask).bit_length()-1]))
                    if len(sample)>=90:break
                try:
                    for i,q in enumerate(sample):
                        require(scoped_room(),'disk or stop')
                        now,pairs=geometry(q)
                        require(set(now)==set(V.fives(q)),'winning square mismatch')
                        counts['geometry']+=1
                        if len(q)==32 and not now:
                            for b in (range(225) if i<3 else list(pairs)+rng.sample(range(225),3)):
                                if b in q:continue
                                require(set(pairs.get(b,()))==set(V.fives(q+bytes([b]))),'two-square mismatch')
                                counts['pair_tests']+=1
                        if not now and len(q)==32:
                            for b,ends in pairs.items():
                                if len(ends)!=1:continue
                                a=q+bytes([b])
                                oldrank=s.frozen.get(V.board(a).hex(),[])[:4]
                                if len(oldrank)>=4 or ends[0] in oldrank or not V.in_area(ends[0],a):continue
                                rs=V.check_action(ref,q,b)
                                if rs is None:continue
                                require(bool(rs),'unexpected direct five')
                                fast=V.sole_block_order(ref,a,[u for u in rs if V.in_area(u,a)],oldrank,4)
                                require(len(fast)>=4 and ends[0] in fast[:4],'unforced missing block')
                                counts['checked_sole']+=1
                        flags=[]
                        for label,worker in [('v40',old),('v42',s)]:
                            geometry.cache_clear()
                            start=time.monotonic()
                            worker.dead=start+1.2
                            t=worker.phase_search(q,(36-len(q))//2)
                            counts[label+'_ms']+=round((time.monotonic()-start)*1000,3)
                            if t:
                                g=V.plan_json(q,t)
                                V.verify_phase(ref,g,q,4,worker.frozen,worker.h,max_ply=35)
                                counts[label+'_won']+=1
                            flags.append(bool(t))
                        require(not (flags[0] and not flags[1]),'missed previous win '+V.seq(q))
                        counts['cases']+=1
                        answers[q.hex()]=flags
                        if not now and len(q)==32 and not counts['omission']:
                            for b,ends in pairs.items():
                                if len(ends)!=1:continue
                                rs=V.check_action(ref,q,b)
                                if not rs:continue
                                a=q+bytes([b]);k=V.board(a).hex()
                                block=ends[0]
                                others=[w for w in rs if w!=block and V.in_area(w,a)]
                                if len(others)<4:continue
                                saved=s.frozen.get(k);s.frozen[k]=others[:4]
                                s.endmemo.pop(V.board(q),None);s.dead=time.monotonic()+2
                                t=s.last_three(q)
                                require(t and t is not NotImplemented,'missed frozen exception')
                                V.verify_phase(ref,V.plan_json(q,t),q,4,s.frozen,s.h,max_ply=35)
                                if saved is None:s.frozen.pop(k)
                                else:s.frozen[k]=saved
                                s.endmemo.pop(V.board(q),None)
                                if t[0]=='g':counts['omission']+=1;break
                    print(h,counts,flush=True)
                finally:s.done();old.done()
        require(counts['omission'] and counts['v42_won'] and counts['cases']>=320,'test coverage')
        atomic(X/'end42-cold.json',dict(counts=dict(counts),answers=answers))
    finally:ref.close()
if __name__=='__main__':main()
