"""Check that top and bottom certificates classify the same Black trials.
This is differential testing, not a proof of the implementations' equivalence.
SPDX-License-Identifier: GPL-3.0-only
"""
import collections
import ctypes as C
import os
from pathlib import Path
import random
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from defense import parsed
from reference import OK, FIVE, LONG, FOURS, THREES, judge
from h9_test_foul_reuse import GOOD, BAD

BASE = Path(__file__).resolve().parent
UPPER = BASE.parent / "proof" / "work"
WRAPPER = r"""
#include "replay.cpp"
extern "C" int classify(const uint8_t* stones, int p) {
    static const bool init = (geometry(), true);
    (void)init;
    Board black, white;
    for (int i = 0; i < 225; ++i) {
        if (stones[i] == 1) black.insert(i);
        if (stones[i] == 2) white.insert(i);
    }
    auto v = verdict(black, white, p);
    return v == LEGAL ? 0 : v == WIN ? 1 : 2;
}
"""


def libraries(folder):
    env = os.environ.copy()
    sdk = Path("/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk")
    if sys.platform == "darwin" and sdk.is_dir():
        env.setdefault("SDKROOT", str(sdk))
    common = ["-O2", "-fPIC", "-shared"]
    high = folder / "upper.so"
    low = folder / "lower.so"
    subprocess.run(shlex.split(env.get("CC", "cc")) + common +
                   ["-std=c11", "rules.c", "forbidden.c", "-o", str(high)],
                   cwd=UPPER / "v73", env=env, check=True)
    subprocess.run(shlex.split(env.get("CXX", "c++")) + common +
                   ["-std=c++17", "-I", str(BASE / "src"), "-x", "c++", "-", "-o", str(low)],
                   env=env, input=WRAPPER.encode(), check=True)
    a, b = C.CDLL(str(high)), C.CDLL(str(low))
    arguments = [C.POINTER(C.c_uint8), C.c_int]
    a.line_wins.argtypes = arguments + [C.c_int]
    a.point_foul.argtypes = b.classify.argtypes = arguments
    return a, b


def trials():
    # Every legal B3 of H8 H9. All B5 under this release's W4 choices.
    for p in range(225):
        if p not in (112, 97):
            yield (112,), (97,), p
    for line in (BASE / "data/openings.txt").read_text().splitlines():
        q = parsed(line)
        for p in range(225):
            if p not in q:
                yield q[::2], q[1::2], p
    for q in (GOOD, BAD):
        yield q[:-1:2], q[1::2], q[-1]
    # Exact five simultaneous with an overline, and two ends of a single four.
    for offsets in ((-2, -1, 1, 2, -45, -30, -15, 15, 30), (-1, 1, 2),
                    (-3, -2, -1, 1, 2), (-1, 1, 2, -15, 15, 30), (-1, 1, -15, 15)):
        yield tuple(112 + i for i in offsets), (), 112
    # Pattern tests include artificial boards. These are not histories used
    # in the strategy, and may have unrelated previously completed lines.
    rnd = random.Random(331535)
    for _ in range(700):
        cells = list(range(225))
        rnd.shuffle(cells)
        k = rnd.randrange(6, 85)
        black, white = cells[:k], cells[k:k*2]
        for point in cells[2*k:2*k+80]:
            yield black, white, point


class RuleParity(unittest.TestCase):
    def test_classification(self):
        for name in ("rules.c", "forbidden.c"):
            self.assertEqual((UPPER/"v73"/name).read_bytes(), (BASE/"src"/name).read_bytes())
        self.assertEqual((BASE/"reference.py").read_bytes(),
                         (UPPER/"math_proof/reference.py").read_bytes())
        results = collections.Counter()
        with TemporaryDirectory() as tmp:
            upper, lower = libraries(Path(tmp))
            for b, w, p in trials():
                cells = (C.c_uint8 * 225)()
                for i in b:
                    cells[i] = 1
                for i in w:
                    cells[i] = 2
                old = bytes(cells)
                expected = judge(sum(1<<x for x in b), sum(1<<x for x in w), p)[0]
                answer = 0 if expected == OK else 1 if expected == FIVE else 2
                upper_answer = 1 if upper.line_wins(cells, p, 1) else 2 * upper.point_foul(cells, p)
                lower_answer = lower.classify(cells, p)
                if old != bytes(cells) or upper_answer != answer or lower_answer != answer:
                    self.fail((b, w, p, expected, upper_answer, lower_answer))
                results[expected] += 1
        self.assertEqual(set(results), {OK, FIVE, LONG, FOURS, THREES})
        self.assertGreater(sum(results.values()), 75000)
        if __name__ == "__main__":
            print("Black trials", sum(results.values()), "OK/FIVE/LONG/FOURS/THREES",
                  [results[i] for i in range(5)])


if __name__ == "__main__":
    unittest.main()
