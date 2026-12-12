import unittest
from agenda import Agenda,execute
from multiprocessing.pool import ThreadPool

def run_job(k):return (k, k!=b'a')

class TestOrder(unittest.TestCase):
    def test_recency(self):
        agenda=Agenda({1:{b'a'},2:{b'a',b'b'},3:{b'c',b'd'}}, {b'a',b'b',b'c',b'd'})
        self.assertEqual(agenda.next(),b'a')
        agenda.observe(b'a',False)
        self.assertEqual(agenda.next(),b'd')
        agenda.observe(b'd',True)
        self.assertEqual(agenda.next(),b'c')
        agenda.observe(b'c',True)
        self.assertEqual(agenda.next(),b'b')
        agenda.observe(b'b',True)
        self.assertEqual(agenda.left[3],0)
        self.assertIsNone(agenda.next())
    def test_shared(self):
        keys=[bytes([j]) for j in range(64)]
        deps={i:set(keys[:i+1]) for i in range(64)}
        with ThreadPool(5) as p:results=list(execute(p,5,deps,dict(zip(keys,keys)),run_job))
        self.assertEqual(sorted(v for v,r in results),keys)
    def test_success(self):
        a=Agenda({1:{b'a'},2:{b'a',b'b'},3:{b'c'}},{b'a',b'b',b'c'})
        self.assertEqual(a.next(),b'a')
        a.observe(b'a',True)
        self.assertEqual(a.left[2],1)
        self.assertEqual(a.left[1],0)
    def test_limit(self):
        a=Agenda({1:{b'a',b'b'},2:{b'c'}},{b'a',b'c'})
        self.assertEqual(a.next(),b'c')
if __name__=='__main__':unittest.main()
