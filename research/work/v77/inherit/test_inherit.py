"""Tests use the real local v75 inputs. Run from the repository root."""
from random import Random
import unittest

from . import ALL, Inherit, bits, colored, mask, replay
from .compact import wins
from reference import completions


class Inheritance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = Inherit()

    def parent(self, j):
        return self.src.f.parents[self.src.f.order[j]]

    def test_geometry(self):
        rng = Random(7701)
        for n in range(1, 18):
            for _ in range(10):
                p = rng.sample(range(225), 2*n)
                B, W = mask(p[:n]), mask(p[n:])
                self.assertEqual(wins(B) & ~W, completions(B, W))
        for m in (range(4), range(5), [0, 1, 2, 4, 5], [30, 46, 62, 78]):
            B = mask(m)
            self.assertEqual(wins(B), completions(B, 0))

    def test_real_sources(self):
        for j, w, tag in [(4321, 0, 'sweep'), (5269, 62, 'deep'), (8181, 0, 'transfer'),
                          (8181, 93, 'leaf-short'), (8814, 0, 'vcf'), (18657, 69, 'paired')]:
            p = self.parent(j)
            row, = self.src.records(p, only=1 << w)
            self.assertEqual((row[0], row[2]), (w, 'v75-'+tag))
            self.assertTrue(row[1])
            self.assertLessEqual(row[1][-1][1]+len(p)+1, 35)

    def test_open_mask(self):
        p = self.parent(39494)
        gap = (1 << 97) | (1 << 157)
        self.assertEqual(self.src.missing(p), gap)
        self.assertEqual(mask(self.src.edges(p)), ALL & ~(gap | mask(p)))
        self.assertEqual(self.src.edges(p, only=gap), {})
        self.assertEqual(self.src.edges(p, only=mask(p)), {})
        # Same physical stones. White's two placements are interchanged.
        r = bytes([p[0], p[3], p[2], p[1], p[4]])
        self.assertEqual(self.src.missing(r), gap)
        self.assertEqual(self.src.edges(r, only=1), self.src.edges(p, only=1))
        with self.assertRaises(ValueError):
            self.src.edges(p, only=-1)
        with self.assertRaises(KeyError):
            self.src.edges(bytes([112, 0, 113]))

    def test_closed_child(self):
        p = self.parent(4321)
        seen = set()
        records = self.src.export({p: 1 << 63}, seen=seen)
        h, t, src = records[0]
        a = bytes.fromhex(h)
        self.assertEqual((a, t, src), (p+bytes([63, 79]), None, 'v75-child'))
        self.assertEqual(self.src.missing(a), 0)
        self.assertEqual(len(records), 201)
        self.assertEqual(len(seen), len(records))
        self.assertEqual({bytes.fromhex(h) for h, t, _ in records[1:] if t},
                         {a+bytes([w]) for w in bits(ALL & ~mask(a))})
        self.assertEqual(self.src.export({p: 1 << 63}, seen=seen), [])
        self.assertEqual(self.src.export({p: 1 << 217}), [])
        self.assertIn(colored(p+bytes([63])), seen)

    def test_tamper(self):
        p = self.parent(8181)
        t = self.src.edges(p, only=1)[0]
        t[-1][0] = 112
        with self.assertRaises(ValueError):
            replay(p+b'\x00', t)


if __name__ == '__main__':
    unittest.main()
