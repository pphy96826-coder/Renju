"""Regressions for resumable search, proof hand-off, order and parent assembly.
SPDX-License-Identifier: GPL-3.0-only
"""
import gzip,io,json,tempfile,unittest
from pathlib import Path
from defense import Worker,Replay,accept,parsed,encode,digest,header,raw
from check import symmetry
from agenda33 import Frontier,signature,graph,order_by,ranks_from
from join33 import attach
from split import Assembly
from partial33 import coverage
from widen33 import frame,subset,existing
Q=parsed('H8 H9 I14 G9 C1')
EX='build/advance'
def engine(budget,end=21,width=3,**cfg):
    return Worker(end,budget,width,EX,dict(FRESH=1,CBITS=13,**cfg))
def ledger(cap=200):
    with engine(cap,EDGE_DEPTH=5,SPILL_EDGES=1)as e:
        rec,data=e.search(Q)
        if data is not None or rec['result']!='LIMIT':raise AssertionError('wanted partial')
        return e.journal()
class Incremental(unittest.TestCase):
    def test_live_budget_identity(self):
        with engine(3000)as e:r,d=e.search(Q)
        with engine(10,LIVE_CEILING=1)as e:
            s,f=e.search(Q,resume=lambda old,k,n: {10:200,200:3000}[old])
        self.assertEqual((r['visits'],d),(s['visits'],f))
        self.assertEqual(s['extensions'],[200,3000])
        self.assertEqual(s['pauses'],2)
        with Replay(cross=True)as v:self.assertEqual(accept(s,f,v,Q)['result'],'SAFE')
    def test_denied_budget_does_not_leak_into_next_job(self):
        with engine(100,LIVE_CEILING=1)as w:
            r,d=w.search(Q)
            self.assertEqual((r['result'],d),('LIMIT',None))
            a,f=w.search(Q,resume=lambda *args:3000)
            b,g=w.search(Q)
            self.assertEqual(a['pauses'],1);self.assertIsNotNone(f)
            self.assertEqual((b['visits'],g),(101,None))
    def test_recover_into_broader_white(self):
        with engine(3000,width=4,SPILL_EDGES=1,EDGE_DEPTH=5)as w:
            s,f=w.search(Q,seed=ledger())
            r,d=w.search(Q)
        self.assertTrue(s['loaded'] and s['old_edges'])
        self.assertEqual(r['loaded'],0)
        self.assertLess(s['visits'],r['visits'])
        with Replay(cross=True)as v:
            v.check(f,Q,21);v.check(d,Q,21)
    def test_empty_journal(self):
        with engine(2000,SPILL_EDGES=1,EDGE_DEPTH=5)as w:
            r,d=w.search(Q,seed=b'WEDGE1 0\n')
            self.assertEqual(r['loaded'],0)
            self.assertIsNotNone(d)
    def test_journal_never_counts_as_certificate(self):
        src=io.BytesIO(ledger())
        out=bytearray(src.readline())
        while line:=src.readline():
            out+=line
            n=int(line.split()[2]);data=src.read(n)
            out+=data[:1]+bytes([239])*(n-1)
        with engine(3000,SPILL_EDGES=1,EDGE_DEPTH=5)as w:
            r,d=w.search(Q,seed=bytes(out))
        self.assertGreater(r['old_edges'],0)
        with self.assertRaises(ValueError):
            with Replay()as v:accept(r,d,v,Q)
        self.assertNotEqual(r['result'],'SAFE')
    def test_narrow_only_as_hint(self):
        with engine(90000,STAGES='0:2:3:18,0:4:3:28',B_LAYERS=1,RESET_STAGE=1,EDGE_DEPTH=5)as w:
            r,d=w.search(Q)
        self.assertEqual((r['won_stage'],r['stages']),(3,2))
        self.assertGreater(r['top_visits'],0);self.assertGreater(r['old_edges'],0)
        with Replay(cross=True)as v:v.check(d,Q,21)
    def test_ladder_materialization(self):
        with engine(9000,STAGES='17:0:3:20,19:0:3:20',STRICT_LADDER=1)as w,Replay(cross=True)as v:
            r,d=w.search(Q)
            for t in (17,19):
                lower=(w.base/('proof.earlier-1-%d'%t)).read_bytes()
                v.check(lower,Q,t)
                with self.assertRaises(ValueError):v.check(lower,Q,21)
            v.check(d,Q,21)
            self.assertEqual(r['won_stage'],3)
        with engine(8,STAGES='17:0:3:20,19:0:3:20',STRICT_LADDER=1)as w:
            r,d=w.search(Q)
            self.assertEqual(r['result'],'LIMIT')
            self.assertIsNone(d)
            self.assertEqual(r['stages'],1)
    def test_all_black_fifths_with_changes_of_axis_and_move_order(self):
        parent=Q[:4];root=Assembly(parent,13)
        root.spool=tempfile.SpooledTemporaryFile()
        root.todo=tuple(b for b in range(225)if b not in parent);root.store(-1,b'\xff')
        with engine(5000,13)as w,Replay(cross=True)as verify,tempfile.TemporaryDirectory()as td:
            for b in root.todo:
                q=parent+(b,);t=b%8
                src=tuple(symmetry(p,t)for p in (q[0],q[1],q[4],q[3],q[2]))
                r,d=w.search(src)
                self.assertIsNotNone(d)
                f=Path(td)/'record.gz'
                f.write_bytes(gzip.compress(d))
                r['certificate']=str(f)
                root.store(b,attach(q,r,13))
                if len(root.parts)==221:
                    self.assertFalse(root.ready())
                    with self.assertRaises(ValueError):root.finalize(verify,None)
            r=root.finalize(verify,None)
            self.assertEqual((r['result'],r['exceptions']),('SAFE',221))
class AgendaTests(unittest.TestCase):
    def test_shared_and_blocked(self):
        s=Frontier({'a':[1,2],'b':[1,3]},[1,2,3],{})
        self.assertEqual(s.next(),1)
        s.observe(1,True)
        while not s.done():
            k=s.next();s.observe(k,k==3)
        self.assertEqual(s.closed,{'b'});self.assertEqual(s.left['a'],1)
    def test_focus_defers_only_blocked_jobs(self):
        s=Frontier({'a':[1,2],'b':[2,3,6],'c':[4,5]},[1,2,3,4,6],focus=True)
        self.assertEqual(s.next(),1)
        s.observe(1,False)
        self.assertEqual(s.next(),2)
        s.observe(2,True)
        self.assertEqual(s.next(),3)
        s.observe(3,True)
        self.assertEqual(s.next(),6)
        s.observe(6,True)
        self.assertIsNone(s.next())
        self.assertEqual(s.pending,{4});self.assertEqual(s.closed,{'b'})
        self.assertEqual(s.left['a'],1)
    def test_interruptions_never_clear_debt(self):
        s=Frontier({'a':[1,2,3],'b':[2,4]},[1,2,3],{})
        while not s.done():s.observe(s.next(),True)
        self.assertEqual(s.closed,{'a'})
        self.assertEqual(s.left['b'],1)
        with self.assertRaises(ValueError):s.observe(2,True)
    def test_widening_only_after_answers(self):
        s=Frontier({'one':list(range(10))},range(10),{})
        seen=set()
        for width in (2,4,8,10):
            new=[s.next() for _ in range(width-len(seen))]
            self.assertIsNone(s.next());self.assertFalse(seen.intersection(new))
            for k in new:s.observe(k,True)
            seen.update(new)
            self.assertEqual(len(seen),width)
        self.assertEqual(s.closed,{'one'})
    def test_distinguish_depth_colour_and_share(self):
        k=signature(Q,33)
        self.assertNotEqual(k,signature(Q,27))
        for t in range(8):
            self.assertEqual(k,signature(tuple(symmetry(p,t)for p in Q),33))
        self.assertEqual(k,signature((Q[0],Q[3],Q[4],Q[1],Q[2]),33))
        self.assertNotEqual(k,signature((Q[0],Q[2],Q[1],Q[3],Q[4]),33))
    def test_fixture_has_no_future_results(self):
        data=json.loads(Path('live/fixture.json').read_text())
        self.assertEqual(set(data),{'order','priority','available'})
        seq,tasks,prior=frame(data)
        self.assertEqual((len(seq),len(tasks)),(118,984))
        self.assertEqual(sum(set(s)<=tasks.keys()for s in seq.values()),69)
    def test_rank_order_and_current_horizon(self):
        rank=ranks_from('live/tracebase/rank74.json')
        q=Q[:4]
        order=order_by(q,rank,{})
        self.assertEqual(order,sorted(rank[q],key=rank[q].get))
        key=signature(q+(order[5],),33)
        after=order_by(q,rank,{key:2000})
        self.assertEqual(after[0],order[5])
        seq,items,_=graph([q],rank,{},33,[key])
        self.assertNotIn(key,items);self.assertEqual(len(seq[q]),220)
        seq,items,_=graph([q],rank,{},27,[key])
        self.assertEqual(len(seq[q]),221)
    def test_same_batch_only_schedules_deferred(self):
        seq,tasks,prior=frame(json.loads(Path('live/fixture.json').read_text()))
        f=Path('live/tracebase/matched/focus/deferred.txt')
        self.assertEqual(len(subset(tasks,[f],33)),663)
        with self.assertRaises(ValueError):subset(tasks,[f],27)
    @unittest.skipUnless(__import__('shutil').which('zstd'),'install zstd for pool tests')
    def test_roundtrip_of_real_search_cache(self):
        import contextlib
        from pool33 import pack,read
        from queue33 import rows
        with tempfile.TemporaryDirectory()as td,engine(100000,27)as solver,Replay()as v,contextlib.redirect_stdout(io.StringIO()):
            tmp=Path(td);d=tmp/'initial'/'batch';d.mkdir(parents=True)
            r,data=solver.search(Q)
            accept(r,data,v,Q,d/'proofs')
            (d/'trials.jsonl').write_text(json.dumps(r)+'\n')
            p=tmp/'bank.zst'
            pack(d.parent,p)
            copy=tmp/'restored'/'pool'
            audit=read(p,copy,jobs=1)
            self.assertEqual(audit['counts'],{27:1})
            self.assertEqual(existing(copy.parent,27),{signature(Q,27)})
            self.assertFalse(existing(copy.parent,33))
            idx=tmp/'catalog.json'
            self.assertEqual(existing(copy.parent,27,idx),{signature(Q,27)})
            import unittest.mock
            with unittest.mock.patch('widen33.gzip.decompress',side_effect=AssertionError('reread')):
                self.assertEqual(existing(copy.parent,27,idx),{signature(Q,27)})
            src=Path(next(rows(copy/'trials.jsonl'))['certificate'])
            self.assertEqual(gzip.decompress(src.read_bytes()),data)
            src.write_bytes(gzip.compress(data+b'!'))
            with self.assertRaises(ValueError):existing(copy.parent,27,idx)
            with self.assertRaises(ValueError):existing(copy.parent,27)
    def test_partial_not_double_counted(self):
        a=dict(history='H8 H9 I14 G9',end=33)
        b=dict(history='H8 H9 G14 I9',end=27)
        c=coverage([a,b])
        self.assertEqual(c[27]['at_least'],1)
        self.assertEqual(c[33]['thirds'],2)
        with self.assertRaises(ValueError):coverage([a,dict(b,end=33)])
if __name__=='__main__':unittest.main()
