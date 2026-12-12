"""Boundary tests for the accounting layer and compressed witness transport."""
import unittest
from copy import deepcopy
from types import SimpleNamespace
from audit import check_partition
from reach import SOURCE,read,OUT
from mass import verify
from sweep import check_task
import sweep
from kill.api import verify as replay

class LedgerTests(unittest.TestCase):
    def test_malformed_partition(self):
        jobs=[(0,b'p',[17,22],15,50000)]
        doc=dict(source=SOURCE,limit=15,budget=50000,results=[[0,[17,22],[],[],dict(calls=2),0]],
                 counts=dict(calls=2,answered=0,requested=2))
        check_partition(doc,jobs,15,50000)
        for mode in range(4):
            bad=deepcopy(doc)
            if mode==0:bad['limit']=19
            if mode==1:bad['results']*=2
            if mode==2:bad['results'][0][1].pop()
            if mode==3:bad['results'][0][1][0]=23
            with self.assertRaises(ValueError):check_partition(bad,jobs,15,50000)

    def test_fake_mask(self):
        p=bytes([112])
        for m in (0,1,1<<112,1<<225,-1):
            with self.assertRaises(ValueError):verify(p,[bytes([111])],[[[0,1,m]],[]])

    def test_long_donor(self):
        data=read(OUT/'deep.json.gz')
        row=next(r for r in data['results'] if any(t['d']==19 for t in r[2]))
        j,ws,cache,answers,*_=row
        p=bytes.fromhex(cache[0]['p'])[:-1]
        saved=getattr(sweep,'F',None)
        try:
            sweep.F=SimpleNamespace(order={j:0},parents={0:p})
            wins=check_task(row,19)[1]
            self.assertIn(19,wins.values())
            with self.assertRaises(ValueError):check_task(row,15)
            for mode in range(3):
                bad=deepcopy(row)
                if mode==0:bad[3].append(answers[0])
                if mode==1:bad[2][0]['sha256']='0'*64
                if mode==2:bad[3][0][0]=p[0]
                with self.assertRaises(ValueError):check_task(bad,19)
        finally:sweep.F=saved
if __name__=='__main__':unittest.main()
