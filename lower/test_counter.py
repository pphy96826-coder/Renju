"""Regression tests for the strict attack / survival interface."""
import copy,gzip,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from defense import Worker,Replay,parsed
from attack_proof import tag,replay
from attack_graph import Graph,key
from check import symmetry
class CounterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.target=[parsed(q)for q in Path('live/counter12.txt').read_text().splitlines()]
        cls.engine=Path('build/upper/v75')
        cls.data=json.loads(gzip.decompress(Path('release/H9-counter12.json.gz').read_bytes()))
    def check(self,d,t=29):
        return replay(d,t,self.engine,self.target)
    def test_all_attack_leaves(self):
        r=self.check(self.data)
        self.assertEqual(list(r['bounds'].values()),[29,27,29])
        self.assertEqual((r['leaves'],r['joins'],r['checks']),(1261,6,2095561))
    def test_attacks_reject_tampering(self):
        with self.assertRaises(ValueError):self.check(self.data,27)
        d=copy.deepcopy(self.data)
        r=d['nodes'][tag(self.target[0])]
        r['black']=112
        with self.assertRaises(ValueError):self.check(d)
        d=copy.deepcopy(self.data)
        child=next(k for k,v in d['nodes'].items()if 'token'in v)
        del d['nodes'][child]
        with self.assertRaises((ValueError,KeyError)):self.check(d)
    def test_universal_black_join_requires_last_white_move(self):
        g=Graph();q=self.target[0][:-1]
        ws=[w for w in range(225)if w not in q]
        def one(w):
            b=next(i for i in range(225)if i not in q and i!=w)
            return q+(w,),29,b,'fixture'
        g.add(q,[one(w)for w in ws[:-1]]);g.seal()
        self.assertNotIn(key(q[:-1]),g.nodes)
        self.assertEqual(g.open[q],[ws[-1]])
        g.add(q,[one(ws[-1])]);g.seal()
        self.assertEqual(g.nodes[key(q[:-1])][0],29)
        self.assertNotIn(q,g.open)
    def test_negative_cache_is_one_way(self):
        q=self.target[0];b=self.data['nodes'][tag(q)]['black']
        with TemporaryDirectory()as tmp:
            path=Path(tmp)/'losses'
            path.write_text(' '.join(map(str,(9,b,*q)))+'\n')
            cfg={'LOSSES':path}
            with Worker(29,20000,6,'build/dual',cfg)as w:
                for m in range(8):
                    h=tuple(symmetry(p,m)for p in q)
                    r,d=w.search(h)
                    self.assertEqual((r['result'],r['attack_cuts'],d),('UNKNOWN',1,None))
                r,d=w.search(q[:-1]+(0,))
                self.assertEqual(r['attack_cuts'],0)
            with Worker(27,20000,6,'build/dual',cfg)as w:
                self.assertEqual(w.search(q)[0]['attack_cuts'],0)
if __name__=='__main__':unittest.main()
