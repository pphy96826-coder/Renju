"""Small tests on the E11 source and the H11 alternative opening only."""
import gzip
import json
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from .transfer import (D4, INV, HERE, OPENING, Source, audit, coord, opening,
                           point, replay, turn, write)
else:
    from transfer import (D4, INV, HERE, OPENING, Source, audit, coord, opening,
                          point, replay, turn, write)


class Rebinding(unittest.TestCase):
    def test_openings(self):
        self.assertEqual(opening(coord('E11')),OPENING)
        self.assertEqual(point(opening(coord('H9'))[-1]),'I9')
        self.assertEqual(point(opening(coord('G9'))[-1]),'G7')
        for w,b in [('G9','I7'),('H9','I7'),('H11','H11')]:
            with self.assertRaises(ValueError):
                opening(coord(w),coord(b))

    def test_actual_coverage(self):
        for stem,expected in [('H8-E11-I7',{'A15':27,'O1':23,'G9':25,'J9':25}),
                              ('H8-H11-I7',{'A15':23,'O1':23,'E11':27})]:
            path=HERE/'samples'/(stem+'.proof.json.gz')
            report=audit(path)
            depths={point(bytes.fromhex(q)[-1]):d for q,d in report['depths'].items()}
            self.assertEqual(depths,expected)
            self.assertFalse(report['complete'])
            self.assertEqual(report['unused'],0)
        base=json.loads((HERE/'direct/H8-H11-I7.routes.json').read_bytes())
        enhanced=json.loads((HERE/'samples/H8-H11-I7.routes.json').read_bytes())
        self.assertEqual([base['verified'],enhanced['verified']],[1,3])
        for w in ('A15','O1'):
            self.assertEqual(base['routes'][w]['gap_count'],2)
            self.assertEqual(enhanced['routes'][w]['gap_count'],0)

    def test_target_swap_and_symmetry(self):
        s=Source()
        p=opening(coord('H11'))
        q=p+bytes([coord('E11')])
        self.assertTrue(any('reordered' in tag for tag,t in s.candidates(q)))
        t=[[79,3,-1],[108,3,-1],[78,5,62,1],[93,7,-3,0,37,2,79,2,107,2]]
        for k in range(8):
            self.assertEqual(turn(turn(t,k),D4.index(INV[k])),t)

    def test_omissions_rejected(self):
        raw=gzip.decompress((HERE/'samples/H8-H11-I7.proof.json.gz').read_bytes())
        with TemporaryDirectory(dir=HERE) as tmp:
            for kind in ('missing','duplicate','undeclared','occupied'):
                doc=json.loads(raw)
                if kind=='missing':
                    doc['proofs']=[r for r in doc['proofs'] if r[0]!='704380007f41']
                elif kind=='duplicate':
                    doc['claims'].append(doc['claims'][0])
                elif kind=='undeclared':
                    doc['claims'].append('70438060')
                else:
                    r=next(v for v in doc['proofs'] if v[1])
                    r[1]=[[112,1,-2]]
                path=HERE/tmp/'corrupt.json.gz'
                write(path,doc)
                with self.assertRaises(ValueError,msg=kind):
                    audit(path)


if __name__=='__main__':
    unittest.main()
