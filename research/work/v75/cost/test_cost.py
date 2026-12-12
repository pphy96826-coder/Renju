import json
from pathlib import Path
import unittest
from api import rank

HERE=Path(__file__).resolve().parent
BASE=bytes([112,97])

def cell(m):return ord(m[0])-65+15*(15-int(m[1:]))
def setup(bs,ws):return bytes(cell(m) for pair in zip(bs.split(),ws.split()) for m in pair)
def candidate(b,floor=None,covered=None):
    item=dict(b=b,covered={} if covered is None else covered)
    if floor is not None:
        item.update(ws=list(range(8)),scores=[1.0]*7+[floor])
    return item

class CostTest(unittest.TestCase):
    def test_no_eight_reply_shortcut(self):
        x=candidate(98,1.,{w:3 for w in range(8)})
        top,=rank(BASE,[x])
        self.assertEqual((top['covered'],top['total'],top['missing']),(8,222,214))
        self.assertEqual(set(top['todo']),set(range(225))-set(BASE)-{98}-set(range(8)))
        self.assertNotEqual(top['decision'],'review')

    def test_input_guard(self):
        for bad in [dict(b=98),candidate(True),candidate(-1),candidate(98,float('nan')),
                    candidate(98,.1,{225:3}),candidate(98,.2,{97:3}),candidate(98,.3,{98:3}),
                    candidate(98,.7,{0:1}),candidate(98,.6,{10:33}),candidate(98,.7,{3:2}),
                    dict(b=98,covered={},scores=[1.]*8),dict(b=98,covered={},ws=[0]*8,scores=[1.]*8),
                    dict(b=98,covered={},ws=list(range(8)),scores=[.8]*7),
                    dict(b=98,covered={},ws=[97]+list(range(7)),scores=[.8]*8),
                    dict(b=98,covered={},failures={5:-1}),dict(b=98,covered={},length=float('nan'))]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):rank(BASE,[bad])
        with self.assertRaises(ValueError):rank(BASE,[candidate(98)]*2)
        for bad in (bytes([112]),bytes([3,96]),bytes([112,97,0,1]),bytes([112,97,97,10])):
            with self.subTest(prefix=bad),self.assertRaises(ValueError):rank(bad,[candidate(98)])

    def test_pins(self):
        rejected={}
        selected=rank(BASE,[candidate(98,1),candidate(127,.61)],locked=127,current=127,
                      stalls=2,rejected=rejected)
        self.assertEqual(rejected,{98:'locked'})
        self.assertEqual([(x['b'],x['decision']) for x in selected],[(127,'locked')])
        self.assertFalse(rank(BASE,[candidate(98)],locked=127))

    def test_black_legality(self):
        for black,white in [
          ('H8 G8 F8 I5 I6 I7','A1 C1 E1 G1 I1 K1'),
          ('H8 G8 F8 I5 I6 I7 I9 I10','A1 C1 E1 G1 I1 K1 M1 O1')]:
            p=setup(black,white)
            rejected={}
            self.assertEqual(rank(p,[candidate(cell('I8'))],locked=cell('I8'),rejected=rejected),[])
            self.assertEqual(rejected,{cell('I8'):'illegal'})
        p+=bytes([cell('J8'),cell('A3')])
        self.assertEqual(rank(p,[candidate(cell('I8'))])[0]['decision'],'immediate')
        self.assertEqual(rank(BASE,[candidate(112),candidate(0)]),[])

    def test_white_counter(self):
        p=setup('H8 G8 F8 H9 I9','A1 B1 C1 D1 F1')
        rejected={}
        self.assertFalse(rank(p,[candidate(cell('I8'),1.)],rejected=rejected))
        self.assertEqual(rejected[cell('I8')],'immediate_white_win')

    def test_cap(self):
        q=bytes.fromhex('7040802462324e2f7e8c6e5e817f311608907271524254465664555365574563')
        legal={w:1 for w in set(range(225))-set(q)-{0x35}}
        x=candidate(0x35,covered=legal)
        self.assertEqual(rank(q,[x])[0]['decision'],'review')
        self.assertEqual(rank(q,[x],cap=33),[])
        legal.pop(0x25)
        self.assertEqual(rank(q,[x])[0]['todo'],[0x25])
        with self.assertRaises(ValueError):rank(q,[x],cap=36)

    def test_risk_and_slack(self):
        a=candidate(98,.93)
        # Synthetic cost data for testing policy only. Never a proof claim.
        b=candidate(127,.92,{w:9 for w in range(30)})
        self.assertEqual(rank(BASE,[a,b],floor_slack=.015)[0]['b'],127)
        self.assertEqual(rank(BASE,[a,b],floor_slack=0)[0]['b'],98)
        b['scores'][-1]=.5
        self.assertEqual(rank(BASE,[a,b])[0]['b'],98)
        self.assertEqual(rank(BASE,[a,candidate(127)])[0]['b'],98)
        self.assertIsNone(rank(BASE,[candidate(127)])[0]['floor'])
        a['scores'][-1]=.49
        self.assertEqual(rank(BASE,[a,b],current=98)[0]['decision'],'backtrack')

    def test_retry_history_and_stalls(self):
        a,b=candidate(98,.91),candidate(127,.91)
        self.assertEqual(rank(BASE,[a,b],current=98,stalls=1)[0]['b'],98)
        self.assertEqual(rank(BASE,[a,b],current=98,stalls=2)[0]['b'],127)
        a['failures']={13:7}
        best,second=rank(BASE,[a,b])
        self.assertEqual((best['b'],second['failed'],second['todo'][0]),(127,7,13))
        self.assertEqual(second['work']-best['work'],3.)
        a['covered']={13:9}
        self.assertEqual(rank(BASE,[a,b])[0]['failed'],0)

    def test_input_board_respects_black_zone_white_free(self):
        p=setup('H8 G8 F8','A1 B1 C1')
        self.assertTrue(rank(p,[candidate(cell('I8'))]))
        self.assertFalse(rank(p,[candidate(cell('O15'))]))

    def test_benchmark_coverage_consistency(self):
        if not (HERE/'ranked.json').is_file():self.skipTest('benchmark absent')
        report=json.loads((HERE/'ranked.json').read_bytes())
        choices=0
        for row in report['rows']:
            p=bytes.fromhex(row['p'])
            for c in row['choices']:
                choices+=1
                self.assertEqual(c['covered']+c['missing'],224-len(p))
                self.assertLessEqual(c['known_depth'],33-len(p))
            self.assertEqual(row['cost'],row['choices'][0]['b'])
        self.assertEqual(choices,report['summary']['tested_moves'])

if __name__=='__main__':unittest.main()
