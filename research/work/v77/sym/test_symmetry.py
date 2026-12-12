"""No engine or search state is read. Enumerate geometric classes and prefixes."""
import unittest
from itertools import combinations
from symmetry import *

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping,cls.info=audit()
        cls.pins=readpins()

    def test_isometries(self):
        self.assertEqual(len(set(D4)),8)
        lines=set()
        for i in BOARD:
            x,y=i%15,i//15
            for u,v in ((1,0),(0,1),(1,1),(-1,1)):
                if 0<=x+4*u<15 and y+4*v<15:
                    lines.add(frozenset(i+(u+v*15)*j for j in range(5)))
        self.assertEqual(len(lines),572)
        for p in D4:
            self.assertEqual(set(p),BOARD)
            self.assertEqual(p[CENTRE],CENTRE)
            self.assertEqual({frozenset(p[i]for i in l)for l in lines},lines)
            for q in D4:self.assertIn(tuple(p[i]for i in q),D4)

    def test_partition(self):
        seen=set()
        for i in REPS:
            orbit={p[i]for p in D4}
            self.assertFalse(seen&orbit)
            self.assertEqual({representative(x)for x in orbit},{i})
            self.assertEqual(len(orbit)*sum(p[i]==i for p in D4),8)
            seen.update(orbit)
        self.assertEqual(seen,BOARD-{CENTRE})
        self.assertEqual(self.info['orbit_counts'],{4:14,8:21})
        self.assertEqual(len(self.mapping),224)
        self.assertEqual({pt(x[0])for x in self.mapping},seen)
        for w,r,t,b,n in self.mapping:
            g=D4[NAMES.index(t)]
            self.assertEqual(g[pt(r)],pt(w))
            self.assertEqual(g[ROOT_PINS.get(pt(r),pt('I7'))],pt(b))
            self.assertTrue(action(self.pins,{CENTRE},{pt(w)},pt(b)))
            self.assertEqual(n,len(future(self.pins,{CENTRE,pt(b)},{pt(w)})))

    def test_stabilizers(self):
        retained={f['white2']for f in self.info['representatives'] if f['prefix_stabilizer']>1}
        self.assertEqual(retained,{'F10','E11','D12','C13','B14','A15'})
        h=pt('H7');i=pt('I8')
        self.assertEqual(D4[6][h],i)
        self.assertTrue(all(D4[6][pt(s)]==pt(s) for s in ['E11','H8','I7']))
        self.assertNotEqual(D4[6][pt('H10')],pt('H10'))

    def test_pin_filter(self):
        for f in self.info['representatives']:
            if f['white2']=='G9':
                self.assertEqual(f['missing_white4'],['I9'])
                self.assertEqual(f['allowed_pairs'],440)
                self.assertEqual(f['compatible_future_locks'],16)
            else:
                self.assertEqual(f['missing_white4'],[])
                self.assertEqual(f['allowed_pairs'],442)
                self.assertEqual(f['compatible_future_locks'],0)
        self.assertEqual({w:r['count']for w,r in self.info['physical_future_locks'].items()},
                         {'G9':16,'J9':6})
        B={pt('H8'),pt('G7')}; W={pt('G9'),pt('I9')}
        self.assertTrue(action(self.pins,B,W,pt('F7')))
        for b in OPTS:self.assertFalse(action(self.pins,B,W,b))
        self.assertFalse(action(self.pins,{CENTRE},{pt('G9')},pt('I9')))
        self.assertFalse(action(self.pins,{CENTRE},{pt('H9')},pt('I7')))
        self.assertFalse(action(self.pins,{CENTRE,pt('I7')},{pt('E11'),pt('H7')},pt('H7')))

    def test_triple_count(self):
        # Enumerate each triple once; count the number of legal choices of
        # White's first move in the two trial templates separately.
        free=sorted(BOARD-{CENTRE,pt('I7'),pt('H7')})
        idx=[int(i in TRI)for i in BOARD]
        mirror=[idx[D4[6][i]]for i in BOARD]
        one=both=total1=total2=0
        for a,b,c in combinations(free,3):
            n=idx[a]+idx[b]+idx[c]
            k=n+mirror[a]+mirror[b]+mirror[c]
            one+=(n>0);both+=(k>0)
            total1+=n*2;total2+=k*2
        x=self.info['matrix']
        self.assertEqual((one,both,total1,total2),(691526,1103420,1604460,3208920))
        self.assertEqual((one,both,total1,total2),tuple(x[k]for k in
            ('triple_one','triple_both','ordered_one','ordered_both')))

if __name__=='__main__':unittest.main()
