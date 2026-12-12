"""Run python3 -B -m unittest work.v77.checklocks.test_locks at project root."""
import copy
import unittest

from . import guard, must

# The 17-decision G9 path plus the independent H9 decision below.
P = bytes.fromhex('70607e627d5f617f6f8b6e6d5e8e438d8c507b7c9aa83363717241515d4f4e3e6c3f8a')
# Actual 7-ply v75 proof from the locked Black 29 decision.
T = [[79, 3, -1], [108, 3, -1], [78, 5, 62, 1], [93, 7, -3, 0, 37, 2, 79, 2, 107, 2]]


def transforms():
    for swap in range(2):
        for a in range(2):
            for b in range(2):
                def point(x):
                    i, j = divmod(x, 15)
                    if swap:
                        i, j = j, i
                    return (14-i if a else i)*15 + (14-j if b else j)
                yield bytes(map(point, range(225)))


def orient(rows, table):
    rows = copy.deepcopy(rows)
    for row in rows:
        row[0] = table[row[0]]
        if row[2] >= 0:
            row[2] = table[row[2]]
        if row[2] == -3:
            pairs = sorted((table[w], j) for w, j in zip(row[4::2], row[5::2]))
            row[4:] = [x for pair in pairs for x in pair]
    return rows


class CheckLocks(unittest.TestCase):
    def test_18_and_reordering(self):
        pins = [(P[:n], P[n]) for n in range(2, 35, 2)] + [(bytes([112, 97]), 98)]
        for q, b in pins:
            r = bytearray(q)
            r[1::2], r[2::2] = q[1::2][::-1], q[2::2][::-1]
            for p in (q, bytes(r)):
                self.assertEqual(must(p), b)
                self.assertTrue(guard(p, b))
                self.assertFalse(guard(p, 0))
                for table in transforms():
                    self.assertTrue(guard(p, table.index(b), table))
                    self.assertFalse(guard(p, table.index(0), table))
        self.assertEqual(must(bytes([112, 98])), -1)  # G9 reflected, no physical lock
        self.assertEqual(must(bytes([112, 96, 98, 126])), -1)  # swapped colours
        self.assertFalse(guard(bytes([112, 225]), 98))

    def test_default_and_forced(self):
        q = P[:28]
        self.assertTrue(guard(q, T))
        wrong = copy.deepcopy(T)
        wrong[1][0] = 107
        self.assertFalse(guard(q, wrong))  # after the forced White 62
        # Put White 79 on the default route in a policy-only fixture.
        default = copy.deepcopy(T)
        default[-1] = [93, 7, -3, 2, 62, 0, 63, 0]
        self.assertTrue(guard(q, default))
        default[2][0] = 92
        self.assertFalse(guard(q, default))
        self.assertFalse(guard(q, [[93, 1, -2]]))  # false terminal hiding a lock
        self.assertFalse(guard(q, [[93, 3, -1]]))  # implicit Black 78 cannot win

    def test_implicit_endings(self):
        self.assertTrue(guard(P[:32], [[108, 3, -1]]))
        self.assertFalse(guard(P[:32], [[108, 3, -1, 63]]))
        self.assertTrue(guard(P[:32], [[108, 3, -1, 63, 138]]))
        self.assertFalse(guard(P[:32], [[108, 3, 137, 0]]))
        self.assertTrue(guard(P[:34], [[138, 1, -2]]))

    def test_d4_target_coordinates(self):
        for table in transforms():
            inverse = bytes(table.index(i) for i in range(225))
            source = orient(T, inverse)
            self.assertTrue(guard(P[:28], source, table))
            self.assertTrue(guard(P[:28], source, table.__getitem__))
            source[2][0] = inverse[92]
            self.assertFalse(guard(P[:28], source, table))

    def test_actual_quiet_replay(self):
        from work.v75.kill.setcheck import check, VERSION
        import json, hashlib
        q = P[:28]
        token = dict(format=VERSION, p=q.hex(), b=93, d=7, nodes=T)
        raw = json.dumps(token, sort_keys=True, separators=(',', ':')).encode()
        token['sha256'] = hashlib.sha256(raw).hexdigest()
        replay = check(q, token, locked=must(q))
        self.assertTrue(replay['passes'] > 0)
        self.assertTrue(guard(q, T))


if __name__ == '__main__':
    unittest.main()
