"""Real empty branches, alternate starters, portfolio restarts, D4 and forged markers.
SPDX-License-Identifier: GPL-3.0-only
"""
import json,tempfile,gzip,unittest
from contextlib import ExitStack
from pathlib import Path
from defense import Worker,Replay,accept,parsed,encode,header,raw,digest
from forest import Forest
from forest_refine import pending
from check import symmetry
from join33 import terminal_payload,img,attach
from share_moves import transfer,ordered_even
from restart import trial

class EmptyDefense(unittest.TestCase):
    q=parsed('H8 H9 I9 G8 H10 I10 K12 F7')
    def test_all_orientations_end_at_the_move(self):
        with Replay(cross=True)as j:
            for t in range(8):
                h=img(self.q,t)
                cert=transfer(raw(29,self.q,b''),h[:-1],29)
                j.check(cert,h[:-1],29)
                self.assertEqual(header(cert)[3],b'')
                self.assertEqual(terminal_payload(h[:-2],29,h[-2],bytes((h[-1],250,t))),bytes([h[-1]]))
    def test_equal_after_white_move_exchange(self):
        swapped=parsed('H8 H9 I9 F7 H10 I10 K12 G8')
        with Replay(cross=True)as j:
            for t in range(8):
                h=img(swapped,t)
                d=ordered_even(raw(29,self.q,b''),h,29)
                self.assertEqual(header(d)[2],h)
                j.check(d,h,29)
        with self.assertRaises(ValueError):
            ordered_even(raw(29,self.q,b''),swapped[:-1]+parsed('F8'),29)
    def test_no_removal_on_an_ordinary_board(self):
        h=parsed('H8 H9 I9 G8 J10 G7')
        with self.assertRaises((ValueError,RuntimeError,AssertionError)):
            terminal_payload(h[:-2],29,h[-2],bytes((h[-1],250,1)))
        bad=bytes((h[-1],250,8))
        self.assertEqual(terminal_payload(h[:-2],29,h[-2],bad),bad)
    def test_reuse_independent_even_witness(self):
        with tempfile.TemporaryDirectory()as tmp,Replay(cross=True)as j:
            d=Path(tmp)
            q=self.q
            cert=raw(29,q,b'')
            r=dict(head=encode(q),through=29,body_bytes=0,sha256=digest(cert))
            accept(r,cert,j,q,d)
            (d/'trials.jsonl').write_text(json.dumps(r)+'\n')
            tree=Forest(29)
            tree.collect([], [d], [q[:-1]], [], False)
            for t in range(8):
                h=img(q,t)[:-1]
                p=tree.choose(h)
                self.assertEqual(p.kind,'saved')
                j.check(tree.witness(p,h,j,d,None),h,29)
            Path(r['certificate']).write_bytes(gzip.compress(cert+b'\x01'))
            with self.assertRaises(ValueError):tree.witness(p,h,j,d,None)
    def test_blocked_child_cannot_be_joined(self):
        f=Forest(29);q=self.q[:5];a=self.q[:6]
        left=self.q[:7];b=q+parsed('J7');right=b+parsed('K12')
        f.plans[f.k(q)]=[(a,None,(left,)),(b,None,(right,))]
        f.failed[f.k(left)]=29
        p=f.choose(q)
        self.assertTrue(p.possible)
        self.assertEqual(p.leaves,(right,))
        self.assertEqual(p.source[0],b)
        self.assertEqual(f.counts['child_blocked'],1)
    def test_canonical_pending(self):
        q=self.q[:5];left=self.q[:7]
        row=dict(head=encode(q),price=1,leaves=[encode(left),encode(img(left,3))])
        self.assertEqual(pending([row],[encode(img(q,4))],29),[left])
        self.assertEqual(pending([row],[encode(q)],29,9),[])
        self.assertEqual(pending([row],[],29),[])

class Retry(unittest.TestCase):
    def test_native_caps_and_handoff(self):
        q=parsed('H8 H9 I9 G8 I10')
        cfg=dict(LIVE_CEILING=1,FRESH=1,SPILL_EDGES=1,EDGE_DEPTH=5)
        with ExitStack()as stack:
            a=stack.enter_context(Worker(29,240,8,'build/ideas',dict(cfg,LATE_WIDTH=24,LATE_K=7,LATE_VIRTUAL=1)))
            b=stack.enter_context(Worker(29,240,8,'build/ideas',cfg))
            ticks=[]
            r,d,used=trial(q,a,b,[240,530,900,1200,2000],None,ticks.append)
            self.assertIs(used,b)
            self.assertIsNone(d)
            self.assertTrue(r['restarted'])
            self.assertLessEqual(r['visits'],2001)
            self.assertEqual(ticks,sorted(ticks))
            self.assertIn(1000,ticks)
            self.assertGreaterEqual(len(b.journal()),6)
    def test_early_success_never_retried(self):
        q=EmptyDefense.q[:-1]
        cfg=dict(LIVE_CEILING=1,FRESH=1,SPILL_EDGES=1,EDGE_DEPTH=5)
        with Worker(29,100,10,'build/ideas',cfg)as a,Worker(29,100,10,'build/ideas',cfg)as b,Replay(cross=True)as j:
            r,d,used=trial(q,a,b,[100,500,1200],None,lambda _:None)
            self.assertEqual(b.serial,0)
            self.assertIs(used,a)
            self.assertIsNotNone(d)
            j.check(d,q,29)
if __name__=='__main__':unittest.main()
