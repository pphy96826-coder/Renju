"""Real H8 H10 G7 J9 positive case and independent reader rejection tests."""
import gzip
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from work.v77.verify77 import audit, close, key, Reader, replay_batch, scope

HERE = Path(__file__).resolve().parent
FIXTURE = HERE/'claim-H10-J9.json.gz'
META = dict(format='seven-v77', roots=['70527e'], claims=['70527e63'])


class ReaderTests(unittest.TestCase):
    def test_gzip_parallel(self):
        report = audit(2, FIXTURE, save=False)
        self.assertEqual(report['depths'], {'70527e63': 29})
        self.assertEqual(report['remaining'], {'70527e63': 25})
        self.assertEqual(report['sha256'], hashlib.sha256(FIXTURE.read_bytes()).hexdigest())
        self.assertEqual(report['roots']['H10']['missing'], 221)
        self.assertFalse(report['complete'])
        self.assertEqual(report['unused'], 638)

    def test_plain_strict_without_immediate_leaves(self):
        doc = json.loads(gzip.decompress(FIXTURE.read_bytes()))
        doc['proofs'] = [r for r in doc['proofs'] if not r[1] or r[1][-1][1] > 1]
        with TemporaryDirectory(dir=HERE) as tmp:
            path = Path(tmp)/'claim.json'
            out = Path(tmp)/'report.json'
            path.write_text(json.dumps(doc, indent=2))
            result = audit(1, path, output=out, strict=True)
            self.assertEqual(result['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(json.loads(out.read_bytes())['depths'], {'70527e63': 29})
            self.assertEqual(result['unused'], 0)

    def test_absent_and_wrong_openings(self):
        with self.assertRaisesRegex(ValueError, 'missing reply 70527e636e00'):
            close(META, {key(bytes.fromhex('70527e63')): 32+110})
        for roots, claims in [(['704080'], ['70408000']), (['70527e'], ['70607e00']),
                              (['70527e'], ['70527e63']*2), (['70527e'], ['70527e70'])]:
            with self.assertRaises(ValueError):
                scope(dict(META, roots=roots, claims=claims))

    def test_lock_and_false_tactic(self):
        with self.assertRaisesRegex(ValueError, 'locked'):
            replay_batch([['70607e627c', None, 'wrong black 5']])
        with self.assertRaisesRegex(ValueError, 'replay failed'):
            replay_batch([['70527e63', [[110, 1, -2]], 'false five']])

    def test_duplicate_reordered_decision(self):
        doc = dict(META, proofs=[['70607e627d', None, 'one'], ['70627e607d', None, 'two']])
        with TemporaryDirectory(dir=HERE) as tmp:
            path = Path(tmp)/'duplicate.json'
            path.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError, 'duplicate same-colour'):
                audit(1, path, save=False)

    def test_stream_boundaries(self):
        row = ['70527e636e', None, 'X'*(1 << 20)]
        raw = json.dumps(dict(proofs=[row], **META))
        meta = {}
        self.assertEqual(list(Reader(io.StringIO(raw)).rows(meta)), [row])
        self.assertEqual(meta, META)
        for bad in (raw+'[]', raw[:-3], raw.replace('{"proofs":', '{"proofs":[],"proofs":')):
            with self.assertRaises(ValueError):
                list(Reader(io.StringIO(bad)).rows({}))


if __name__ == '__main__':
    unittest.main()
