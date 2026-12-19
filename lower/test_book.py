"""Cross-check the book extractor, accelerated keys and incremental merge.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import gzip,json,sys,unittest
from defense import parsed,encode,digest
from bank import canonical
from join33 import img
from attack_keys import address,children
from attack_graph import Graph,replay,bounded_replays
import advance_graph
import book_attack,book_probe,book_wave,book_repair
import graft_attack as ga
from check import cell,symmetry

class BookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(Path('build/upper/v75').resolve()))
        from kill import api
        cls.api=api;cls.book=book_attack.Book('build/upper-index.bin')
        cls.q=parsed('H8 H9 I9 G10 J10')
    def test_exact_children(self):
        for h in ('H8','H8 H9 I9','H8 H9 I9 I8 G10','H8 H9 I9 I8 G10 G9 H11 G10 J7'):
            for t in range(8):
                q=img(parsed(h),t);child=children(q)
                self.assertEqual(address(q),canonical(q,0))
                for w in range(225):
                    if w in q:continue
                    self.assertEqual(child(w),canonical(q+(w,),0))
                    self.assertEqual(ga.key(q+(w,)),child(w).hex())
        with self.assertRaises(ValueError):children(parsed('H8 H9'))
    def test_replay_limits(self):
        r,m=book_attack.one(self.book,self.q,31,self.api,30,None,parsed('A15 G7 K11'))
        self.assertEqual(r['refuted'],1);self.assertFalse(r['full'])
        self.assertEqual(set(r['open']),{'G7','K11'})
        self.assertEqual(m['totals'],dict(checks=1,replayed=1,late=1,cost=1))
        with self.assertRaises(ValueError):self.book.path(parsed('H8 H9 I9 G10 J11'))
    def test_rebind(self):
        h=self.q+parsed('A15')
        token=self.book.candidate(self.book.path(h),h,self.api)
        for t in range(8):
            target=bytes(img(h,t));moved=dict(ga.rotated(token,t),p=target.hex())
            moved['sha256']=self.api._digest(moved)
            r=self.api.verify(target,moved,3)
            self.assertEqual(r['b'],symmetry(token['b'],t))
        conflict=self.q+(token['b'],)
        x=dict(token,p=bytes(conflict).hex());x['sha256']=self.api._digest(x)
        with self.assertRaises(ValueError):self.api.verify(bytes(conflict),x,3)
    def test_implicit(self):
        h=parsed('H8 A1 I8 A2 J8 A3 K8 G8')
        token=self.book.candidate(0,h,self.api)
        self.assertEqual(self.api.verify(bytes(h),token,1)['d'],1)
        with self.assertRaises(ValueError):self.book.candidate(0,self.q+parsed('A15'),self.api)
    def test_shards_and_restore(self):
        with TemporaryDirectory()as tmp:
            d=Path(tmp)
            r,m=book_attack.one(self.book,self.q,31,self.api,4,d)
            (d/'cost.jsonl').write_text(json.dumps(m)+'\n')
            (d/'trials.jsonl').write_text(json.dumps(r)+'\n')
            expected=replay((d,r));self.assertEqual(len(expected[1]),218)
            with ThreadPoolExecutor(max_workers=3)as pool:
                self.assertEqual(list(bounded_replays(pool,[(d,r)])),[expected])
                bad=dict(r,branches=r['branches']+[r['branches'][0]])
                with self.assertRaises(ValueError):list(bounded_replays(pool,[(d,bad)]))
            g=Graph();g.add(*expected);g.seal();g.emit(d/'g')
            pin=advance_graph.read(d/'g')[0]
            u=Graph();self.assertEqual(advance_graph.load(u,d/'g',pin),218)
            u.seal();u.emit(d/'copy')
            for name in ('graph.json','index.jsonl','losses.txt','survivors.txt'):
                self.assertEqual((d/'g'/name).read_bytes(),(d/'copy'/name).read_bytes())
            with self.assertRaises(ValueError):advance_graph.load(Graph(),d/'g','0'*64)
            mask=book_probe.bands(d/'g/survivors.txt',31)
            only=book_probe.allowed(self.q,mask)
            self.assertEqual(only,set(parsed('G7 K11')))
            for t in range(8):self.assertEqual(book_probe.allowed(img(self.q,t),mask),set(img(only,t)))
            self.assertEqual(len(book_probe.allowed(self.q,book_probe.bands(d/'g/survivors.txt',7))),220)
            nextmoves,_=book_wave.targets(self.book,[d],[],31)
            self.assertEqual(len(nextmoves),2)
            repairs,_=book_repair.choose([d],31)
            self.assertEqual({w for q,w in repairs},only)
    def test_cost_and_rotation(self):
        row=[0,7,-3,1,1,2,212,8,223,3]
        for t in range(8):
            v=ga.rotated(dict(nodes=[row],b=0),t)['nodes'][0]
            self.assertEqual(v[4::2],sorted(v[4::2]))
            self.assertEqual(dict(zip(v[4::2],v[5::2])),{symmetry(x,t):i for x,i in zip(row[4::2],row[5::2])})
            self.assertEqual(v[2:4],[-3,1])
if __name__=='__main__':unittest.main()
