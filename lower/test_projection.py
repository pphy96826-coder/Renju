"""Small regressions for simulated completion time and the display interval."""
import unittest
from projection import remaining,calibrated
class Projection(unittest.TestCase):
    def setUp(self):
        self.job=dict(n=3,jobs=2,cap=100)
        self.prev=dict(name='r10',cap=100,events=[(i,int(i%2==0),100)for i in range(14)])
        self.obs={1:('yield',30,13),2:('yield',30,13)}
        self.began={1:10,2:10}
    def test_two_waves(self):
        r=remaining(self.obs,self.began,13,self.job,self.prev,10)
        self.assertEqual(r['eta_model'],30)
        self.assertEqual(r['eta_low'],30)
        for t,n in r['predicted_curve']:self.assertTrue(13<=t<=30 and 0<=n<=3)
        self.assertEqual(r,remaining(self.obs,self.began,13,self.job,self.prev,10))
    def test_hold_when_data_missing(self):
        for p,s in [(self.prev,0),(None,10),({**self.prev,'events':[]},10)]:
            self.assertEqual(remaining(self.obs,self.began,13,self.job,p,s),{})
        self.assertEqual(remaining({1:('return',93,13)},self.began,13,self.job,self.prev,10),{})
        self.assertEqual(remaining(self.obs,self.began,13,{**self.job,'n':1},self.prev,10),{})
    def test_passed_jobs_not_counted_twice(self):
        r=remaining({**self.obs,2:('done',100,12)},self.began,13,self.job,self.prev,10)
        self.assertEqual(r['eta_model'],23)
        self.assertLessEqual(r['estimated_more'],2)
    def test_use_past_only(self):
        raw=dict(eta_low=110,eta_high=110,eta_model=110,basis='r09')
        history=[dict(round='r%02d'%i,rows=[dict(work=6,simulated=10)]*18)for i in [8,9]]
        self.assertFalse(calibrated(raw,history[:1],100))
        first=calibrated(raw,history,100)
        self.assertEqual((first['eta_low'],first['eta_high']),(106,114))
        history.append(dict(round='r10',rows=[dict(work=99,simulated=10)]*18))
        self.assertEqual(calibrated(raw,history,100),first)
        self.assertEqual(calibrated(raw,history,109)['eta_low'],109)
if __name__=='__main__':unittest.main()
