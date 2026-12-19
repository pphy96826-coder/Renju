"""Boundaries between a producer, scheduler and independent replay."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from contextlib import redirect_stdout
import io,gzip,json,unittest
from defense import Replay,encode,parsed
from attack_keys import address
from queue33 import rows
from work_pool import run,ledger_options
from pool_stream import PairQueue,SplitInputs
from offset_axis import mate
from check import symmetry

Q=parsed('H8 H9 I9 I8 G10 H7 G12 G8 I12')
T=mate(Q)

def row(q):
    return json.dumps(dict(through=31,head=encode(q[:-1]),failures=[dict(black=q[-1])]))+'\n'
class Stream(unittest.TestCase):
    def test_earlier_never_covers_the_target(self):
        from pool_stream import earlier_sources, horizon_map, colours
        from work_pool import tasks
        from defense import accept, Worker
        with TemporaryDirectory() as tmp:
            d=Path(tmp)
            q=parsed('H8 H9 I9 I8 G10 G11 J10 K11 F10 I11 G9 I7 L13')
            z=tuple(symmetry(v,3) for v in q)
            m=horizon_map(q,z)
            self.assertEqual(colours(tuple(m[v]for v in q)),colours(z))
            with self.assertRaises(ValueError):
                horizon_map(q,Q)
            with Worker(31,150000,19,'build/mirror')as job,Replay()as judge:
                r,doc=job.search(q)
                accept(r,doc,judge,q,d/'proofs')
                self.assertEqual(r['result'],'SAFE')
            self.assertFalse(earlier_sources([dict(r,through=29),dict(r,result='LIMIT'),
                                              dict(r,verified_nodes=0)],33))
            self.assertIn(address(z),earlier_sources([r],33))
            (d/'trials.jsonl').write_text(json.dumps(r)+'\n')
            plan=d/'plan.json'
            plan.write_text(json.dumps([dict(head=encode(z),leaves=[encode(z)])]))
            self.assertEqual(tasks(json.loads(plan.read_text()),33,set()),[z])
            args=SimpleNamespace(end=33,chunk=120000,limit=500000,plan=plan,jobs=1,
                prev=[d],earlier=[d],out=d/'result',width=19,policy=9,top=30,
                late=27,slice=0,bits=15,cpus=1,probe=0,bank=None,losses=None,
                advice=None,survivors=None,black_guide=None,exe='build/mirror',
                paired=True,fixed_slots=True,follow=[])
            with redirect_stdout(io.StringIO()):run(args)
            rec,=rows(args.out/'pieces/trials.jsonl')
            self.assertEqual((rec['through'],rec['source_through'],rec['source_sha']),
                             (33,31,r['sha256']))
            self.assertGreater(rec['mirror_hits'],0)
            self.assertNotEqual(rec['sha256'],r['sha256'])
            with Replay()as judge:
                raw=gzip.decompress(Path(rec['certificate']).read_bytes())
                self.assertEqual(judge.check(raw,z,33)['verified_nodes'],rec['verified_nodes'])
                with self.assertRaises(ValueError):judge.check(doc,q,33)

    def test_resumed_ledger_replaces_entries(self):
        self.assertEqual(ledger_options([]),{})
        self.assertEqual(ledger_options(['old'])['TRIM_EDGES'],1)
        self.assertEqual(ledger_options(['old'],'fixed'),{})
        self.assertEqual(ledger_options([],'refresh',2)['EDGE_KEEP'],2)
        for mode,scale in [('fixed',2),('auto',0),('refresh',9)]:
            with self.assertRaises(ValueError):ledger_options([],mode,scale)

    def test_prior_donor_still_schedules_target(self):
        a=PairQueue(True)
        rec=dict(result='SAFE',verified_nodes=2,sha256='abc',certificate='file',body_bytes=90)
        a.offer(Q,rec)
        a.offer(Q,dict(rec,certificate='larger',body_bytes=230))
        a.offer(Q,dict(rec,certificate='untested',body_bytes=1,verified_nodes=0))
        a.append(0,T)
        self.assertEqual(a.pop(),(0,T,(Q,'file','abc')))
        a.complete(0,dict(result='LIMIT'))
        self.assertEqual(a.stats['from_previous'],1)
        self.assertEqual(len(a),0)

    def test_priority_on_success(self):
        a=PairQueue(True)
        for idx,q in enumerate((Q,T,Q[:-1]+(100,))):a.append(idx,q)
        self.assertEqual(a.pop(),(0,Q,None))
        a.complete(0,dict(result='SAFE',verified_nodes=1,certificate='data',sha256='sum'))
        self.assertEqual(a.pop(),(1,T,(Q,'data','sum')))
        self.assertEqual(a.pop()[0],2)
        self.assertEqual(len(a),0)

    def test_steal_and_late_result(self):
        a=PairQueue(True);a.append(0,Q);a.append(1,T)
        self.assertEqual(a.pop()[0],0)
        self.assertEqual(a.pop(),(1,T,None))
        for n in (0,1):a.complete(n,{})
        self.assertEqual(len(a),0);self.assertEqual(a.stats['stolen'],1)
        b=PairQueue(True);b.append(2,T);b.pop()
        b.complete(2,dict(result='LIMIT',sha256='ignored',certificate='ignored'))
        b.append(3,Q)
        self.assertEqual(b.pop(),(3,Q,None))

    def test_finite_stream(self):
        with TemporaryDirectory()as tmp:
            d=Path(tmp);p=d/'roots.jsonl'
            reader=SplitInputs([d],31,set())
            self.assertEqual(reader.pull(),([],False))
            p.write_text(row(Q)+row(T)[:7])
            self.assertEqual(reader.pull(),([Q],False))
            self.assertEqual(reader.pull(),([],False))
            with p.open('a')as f:
                f.write(row(T)[7:]+row(tuple(symmetry(w,2)for w in Q)))
            (d/'summary.json').write_text('{}')
            # A D4 duplicate is masked by the whole-board key.
            self.assertEqual(reader.pull(),([T],True))
            self.assertEqual(reader.pull(),([],True))
            self.assertEqual(reader.stats['duplicate'],1)

    def test_schedule_only(self):
        from pool_stream import excluded_prefixes
        from work_pool import tasks,Supplements
        with TemporaryDirectory() as tmp:
            d=Path(tmp);skip=d/'exclude.txt'
            skip.write_text(encode(Q[:6])+'\n')
            mask=excluded_prefixes(skip,31)
            self.assertEqual(mask,{Q[:6]})
            plan=[dict(head=encode(Q[:5]),leaves=[encode(Q),encode(T)])]
            self.assertEqual(tasks(plan,31,set(),mask),[T])
            self.assertEqual(tasks(plan,31,set()),[Q,T])
            (d/'plan-1.json').write_text(json.dumps(plan))
            self.assertEqual(Supplements(d,31,set(),mask).pull(),([T],False))
            (d/'roots.jsonl').write_text(row(Q)+row(T))
            reader=SplitInputs([d],31,set(),exclude=mask)
            self.assertEqual(reader.pull(),([T],False))
            self.assertEqual(reader.stats['excluded'],1)
            skip.write_text(encode(Q))
            with self.assertRaises(ValueError):excluded_prefixes(skip,31)

    def test_ledger_dialects(self):
        import os
        from pool_stream import read_seed
        with TemporaryDirectory() as tmp:
            d=Path(tmp);a=d/'v1/ledger/head.gz';b=d/'v2/pieces/ledger/head.gz'
            folders=[d/'v2',d/'v1']
            for i,p in enumerate((a,b)):
                p.parent.mkdir(parents=True)
                p.write_bytes(gzip.compress(p.name.encode()+bytes([i])))
                os.utime(p,(100+i,100+i))
                self.assertEqual(read_seed(folders,p.name),p.name.encode()+bytes([i]))
            self.assertIsNone(read_seed(folders,'absent'))

    def test_closed_and_wrong_limit(self):
        with TemporaryDirectory()as tmp:
            d=Path(tmp);p=d/'roots.jsonl'
            p.write_text(row(Q));(d/'summary.json').write_text('{}')
            self.assertEqual(SplitInputs([d],31,{address(Q)}).pull(),([],True))
            with self.assertRaises(ValueError):SplitInputs([d],33,set()).pull()
            p.write_text(row(Q)[:-5])
            with self.assertRaises(ValueError):SplitInputs([d],31,set()).pull()

    def test_live_handoff(self):
        with TemporaryDirectory()as tmp:
            d=Path(tmp);p=d/'roots.jsonl'
            p.write_text(row(Q)+row(T));(d/'summary.json').write_text('{}')
            plan=d/'seed.json';plan.write_text('[]');out=d/'pool'
            args=SimpleNamespace(end=31,chunk=90000,limit=350000,plan=plan,jobs=1,prev=[],out=out,
                width=16,policy=9,top=32,late=24,slice=2350000,bits=16,cpus=1,probe=0,
                bank=None,losses=None,advice=None,survivors=None,black_guide=None,
                exe='build/mirror',paired=True,fixed_slots=True,follow=[d])
            with redirect_stdout(io.StringIO()):run(args)
            s=json.loads((out/'summary.json').read_bytes())
            self.assertEqual((s['issued'],s['paired']['from_success'],s['splits']['added']),(2,1,2))
            a,b=rows(out/'pieces/trials.jsonl')
            self.assertEqual(b['source_sha'],a['sha256'])
            self.assertGreater(b['mirror_hits'],0)
            with Replay(cross=True)as checker:
                for r,q in [(a,Q),(b,T)]:
                    raw=gzip.decompress(Path(r['certificate']).read_bytes())
                    self.assertEqual(checker.check(raw,q,31)['verified_nodes'],r['verified_nodes'])

if __name__=='__main__':unittest.main()
