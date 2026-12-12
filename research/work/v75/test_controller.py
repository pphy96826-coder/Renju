"""Targeted selection/rollback checks. No live solver run or changes to results."""
import unittest
from unittest.mock import patch
from copy import deepcopy
import controller as c

def candidate(b,floor):
    return dict(b=b,ws=list(range(8)),scores=[1.]*7+[floor])

def sample(p,*offers):
    return dict(p=p.hex(),offers=list(offers))

def unknown(*args):
    return dict(status='UNKNOWN',stats={'ticks':7})

class TestCheck(unittest.TestCase):
    def setUp(self):
        self.p=bytes([112,82])
        self.offer=sample(self.p,candidate(111,.95),candidate(97,.95))
        with patch.object(c,'search',unknown):
            self.rec=c.decide(self.p,self.offer['offers'],rounds=3,width=1)
        self.assertFalse(c.check_traced(self.offer,self.rec))

    def reject(self,item,r,edits):
        for path,val in edits:
            with self.subTest(path=path):
                z=deepcopy(r);q=z
                for k in path[:-1]:q=q[k]
                q[path[-1]]=val
                with self.assertRaises(ValueError):c.check_traced(item,z)

    def test_maximin_initial(self):
        # A forged record for an inferior first move must fail even if it
        # has a consistent score and the same number of unanswered replies.
        game=sample(self.p,candidate(111,.8),candidate(97,.79))
        r=c.decide(self.p,game['offers'],rounds=0,floor_slack=.04)
        self.assertEqual(r['selected'],111)
        alt=c.decide(self.p,game['offers'][1:],rounds=0,floor_slack=.04)
        with self.assertRaises(ValueError):c.check(game,alt)

    def test_forged_history(self):
        h=self.rec['history']
        self.assertEqual(len(h),4)
        self.reject(self.offer,self.rec,[
            (('history',0,'floor'),1.),
            (('history',0,'cost'),0.),
            (('history',1,'decision'),'review'),
            (('history',2,'b'),0),
            (('history',2,'missing'),5),
            (('history',3,'covered'),5),
            (('selected',),None),
            (('selected',),111 if self.rec['selected']==97 else 97),
            (('history',),[]),
            (('p',),'7061'),
            (('ticks',),0),
            (('records',),[[97,{},[1]]]),
            (('history',),h[:2])])

    def test_missing_or_false_events(self):
        self.reject(self.offer,self.rec,[
            (('trace','batches'),[]),
            (('trace','batches',0),[]),
            (('trace','batches',0,0,0),225),
            (('trace','batches',0,0,1),19),
            (('trace','batches',0,0,2),10000000),
            (('trace','batches',0,0,3),-1),
            (('trace','batches',0,0,4),{}),
            (('trace','version'),0),
            (('trace','width'),2),
            (('trace','rounds'),4)])

    def test_pin_and_two_stalls(self):
        p=bytes([112,97])
        item=sample(p,candidate(111,1.),candidate(98,.55))
        with patch.object(c,'search',unknown):
            r=c.decide(p,item['offers'],rounds=4,width=1)
        self.assertEqual([h['b']for h in r['history']],[98]*5)
        self.assertEqual([ev[0][1:3]for ev in r['trace']['batches']],[[9,15000],[15,50000],[15,180000],[19,200000]])
        self.assertFalse(c.check_traced(item,r))
        self.reject(item,r,[(('history',2,'b'),111),(('selected',),111),
                             (('history',1,'decision'),'keep')])
        # Only this one Black candidate has the higher floor. It should
        # stay first across failures and retry rather than silently widening.
        o=sample(self.p,candidate(97,.95),candidate(111,.94))
        with patch.object(c,'search',unknown):
            z=c.decide(self.p,o['offers'],width=1,rounds=3)
        self.assertEqual([h['decision']for h in z['history']],['start','keep','retry','retry'])
        self.assertFalse(c.check_traced(o,z))

    def test_empty_and_premature(self):
        p=bytes([112,97])
        o=sample(p,candidate(111,1.))
        z=c.decide(p,o['offers'])
        self.assertIsNone(z['selected'])
        self.assertFalse(c.check_traced(o,z))
        o['offers'].append(candidate(98,.7))
        with self.assertRaises(ValueError):c.check_traced(o,z)

    def test_two_batch_backtrack(self):
        if not (c.OUT/'offers.json.gz').exists():self.skipTest('no historical offers')
        item=next(o for o in c.read(c.OUT/'offers.json.gz') if o['p']=='70607e627d716e5f616f8f8d')
        p=bytes.fromhex(item['p'])
        with patch.object(c,'search',unknown):
            rec=c.decide(p,item['offers'],width=1,rounds=3)
        self.assertEqual([(r['b'],r['decision'])for r in rec['history']],
                         [(157,'start'),(157,'keep'),(155,'backtrack'),(157,'replace')])
        self.assertFalse(c.check_traced(item,rec))
        self.reject(item,rec,[(('history',2,'b'),157),
                              (('history',2,'decision'),'replace'),
                              (('trace','batches',1,0,1),9)])

    def test_replay_covered_siblings(self):
        q=bytes.fromhex('7040802462324e2f7e8c6e5e817f311608907271524254465664555365574563')
        a=bytes([0x35])
        # Small independent pre-checked subtree. No need to re-search in check().
        o=sample(q,dict(b=a[0]))
        r=c.decide(q,o['offers'],rounds=2,width=4)
        self.assertTrue(c.check_traced(o,r))
        self.assertEqual(len(r['records']),2)
        self.assertEqual(r['history'][-1]['decision'],'review')
        self.reject(o,r,[(('trace','batches',0,0,4,'d'),3),
                         (('trace','batches',0,0,4),None),
                         (('records',0,2),[0]),
                         (('records',),r['records'][:1]),
                         (('history',2,'decision'),'backtrack')])
        with patch.object(c,'search',side_effect=RuntimeError('no search in audit')):
            self.assertTrue(c.check_traced(o,r))

    def test_legacy_binding(self):
        z=deepcopy(self.rec);del z['trace']
        self.assertFalse(c.check(self.offer,z))
        with self.assertRaises(ValueError):c.check_traced(self.offer,z)
        for change in [{'b':112},{'decision':'backtrack'},{'floor':.98},{'missing':0}]:
            altered=deepcopy(z);altered['history'][0].update(change)
            with self.assertRaises(ValueError):c.check(self.offer,altered)

if __name__=='__main__':unittest.main()
