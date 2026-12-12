from verify76 import *
import unittest,copy
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=json.loads(gzip.decompress((DATA/'proof76.json.gz').read_bytes()))
        cls.q,cls.t=next((h,t)for h,t,_ in d['proofs']if t and t[-1][2]==-3 and len(t[-1])>=6 and len(t)<50)
    def test_horizon(self):
        t=copy.deepcopy(self.t);t[-1][1]+=2
        with self.assertRaises(ValueError):check_leaf((self.q,t))
    def test_attack(self):
        t=copy.deepcopy(self.t);t[-1][0]=112
        with self.assertRaises(ValueError):check_leaf((self.q,t))
    def test_missing_reply(self):
        t=copy.deepcopy(self.t);t[-1]=t[-1][:3]
        with self.assertRaises(ValueError):check_leaf((self.q,t))
    def test_wrong_turn(self):
        with self.assertRaises(ValueError):check_leaf((self.q[:-2],self.t))
    def test_forged_fork(self):
        with self.assertRaises(ValueError):check_leaf(((PREFIX+bytes([0])).hex(),[[111,3,-1]]))
    def test_board(self):
        q=PREFIX+bytes([10,42,134])
        self.assertEqual(canon(q),canon(PREFIX+bytes([134,42,10])))
        self.assertEqual(canon(q),canon(bytes(map(reflect,q))))
        self.assertNotEqual(canon(q),canon(PREFIX+bytes([42,10,134])))
        self.assertNotEqual(canon(q),canon(PREFIX+bytes([10,42,133])))
    def test_prior_white_win(self):
        with self.assertRaises(ValueError):parent(PREFIX+bytes([0,97,1,81,2,126,3,125]))
    def test_white_immediate(self):
        with self.assertRaises(ValueError):parent(PREFIX+bytes([0,97,1,81,2,126,3,125,4,154]))
if __name__=='__main__':unittest.main()
