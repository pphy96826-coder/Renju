"""Isolated load, hot and cold tactical paths, negative tests, and bounded native run."""
import os, sys, time, json, tempfile, hashlib
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
import source_h8_rapfi_cert_v20 as N
from stage import Referee, board, co
from coverage import BASE, require, scoped_room, atomic
import transfer as TX
require(scoped_room(),'STOP')
ref=Referee()
runner=TX.make_search(V,V.Search,TX.load_index(V))
main=V.RUN;results={}
os.environ['RENJU_ADAPTIVE_V26']='1'
try:
    for w in [97,96,82,81]:
        p=bytes([112,w]);h=p.hex()
        rank=json.loads((main/(h+'-progress.json')).read_text())['ranks']
        with tempfile.TemporaryDirectory(dir=BASE) as d:
            V.RUN=N.STATE=Path(d)
            (V.RUN/'backward-v27').mkdir()
            s=runner(p,4,20,50)
            s.frozen=rank;s.trace=V.RUN/'trace.json'
            try:
                require(bool(s.seeds),'missing seeds')
                z=max(s.seeds.values(),key=lambda v:v['n'])
                a=bytes.fromhex(z['p']);k=board(a).hex()
                b=board(a+bytes([z['b']])).hex()
                old=s.frozen[b];s.frozen[b]=old[::-1]
                # Seed ranks have to match even if the position admits a different VCF.
                try:TX.decode(V,s.seeds,a,s.frozen)
                except ValueError:pass
                else:raise ValueError('rank test')
                s.frozen[b]=old
                t=s.phase_search(a,(36-len(a))//2)
                require(t and s.tx['seed_replayed']==1,'no seed replay')
                checks=V.verify_phase(ref,V.plan_json(a,t),a,4,s.frozen,s.h,max_ply=35)
                require(checks==z['n'],'seed size')
                start=time.monotonic()
                s.dead=start+6
                result=s.run()
                require(not result['closed'],'unexpected test closure, check receipt')
                results[h]=dict(checks=checks,visits=s.visits,stats=dict(s.tx))
                print('SMOKE',h,results[h],flush=True)
            finally:s.done()
finally:ref.close()
atomic(BASE/'smoke.json',results)
